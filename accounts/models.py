from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import FileExtensionValidator
from django.conf import settings
from .utils import validate_company_document


class CustomUser(AbstractUser):
    """
    Custom User model extending AbstractUser with role-based access
    """
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('trader', 'Trader'),
        ('customer', 'Customer'),
    ]

    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='customer',
        help_text='User role determines access permissions'
    )

    is_verified = models.BooleanField(
        default=False,
        help_text='For traders: indicates if admin has verified their documents'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_trader(self):
        return self.role == 'trader'

    @property
    def is_customer(self):
        return self.role == 'customer'

    class Meta:
        db_table = 'custom_users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'


def company_document_upload_path(instance, filename):
    """Generate upload path for company documents"""
    return f'company_documents/{instance.user.id}/{filename}'


class TraderProfile(models.Model):
    """
    Extended profile for traders with company information and documents
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='trader_profile'
    )

    company_name = models.CharField(
        max_length=255,
        help_text='Official company name'
    )

    company_registration_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text='Company registration number (optional)'
    )

    company_document = models.FileField(
        upload_to=company_document_upload_path,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx']
            ),
            validate_company_document
        ],
        help_text='Upload company registration document'
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text='Contact phone number'
    )

    address = models.TextField(
        blank=True,
        null=True,
        help_text='Company address'
    )

    # Admin verification fields
    verification_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='pending'
    )

    verification_notes = models.TextField(
        blank=True,
        null=True,
        help_text='Admin notes about verification'
    )

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_traders',
        help_text='Admin who verified this trader'
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the trader was verified'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.company_name} - {self.user.username}"

    @property
    def is_approved(self):
        return self.verification_status == 'approved'

    @property
    def is_pending(self):
        return self.verification_status == 'pending'

    @property
    def is_rejected(self):
        return self.verification_status == 'rejected'

    class Meta:
        db_table = 'trader_profiles'
        verbose_name = 'Trader Profile'
        verbose_name_plural = 'Trader Profiles'

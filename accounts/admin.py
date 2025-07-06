from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import CustomUser, TraderProfile
from .utils import generate_secure_password


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Custom User Admin with role-based filtering and display
    """
    list_display = ('username', 'email', 'role', 'is_verified', 'is_active', 'date_joined')
    list_filter = ('role', 'is_verified', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)

    fieldsets = UserAdmin.fieldsets + (
        ('Role & Verification', {
            'fields': ('role', 'is_verified')
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(role__in=['trader', 'customer'])


@admin.register(TraderProfile)
class TraderProfileAdmin(admin.ModelAdmin):
    """
    Trader Profile Admin for document verification and management
    """
    list_display = (
        'company_name',
        'user_username',
        'user_email',
        'verification_status_badge',
        'created_at',
        'verified_at'
    )

    list_filter = ('verification_status', 'created_at', 'verified_at')
    search_fields = (
        'company_name',
        'user__username',
        'user__email',
        'company_registration_number'
    )

    readonly_fields = ('created_at', 'updated_at', 'verified_at', 'verified_by')

    fieldsets = (
        ('Company Information', {
            'fields': (
                'user',
                'company_name',
                'company_registration_number',
                'phone_number',
                'address'
            )
        }),
        ('Documents', {
            'fields': ('company_document', 'document_preview')
        }),
        ('Verification', {
            'fields': (
                'verification_status',
                'verification_notes',
                'verified_by',
                'verified_at'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def user_username(self, obj):
        return obj.user.username
    user_username.short_description = 'Username'

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Email'

    def verification_status_badge(self, obj):
        colors = {
            'pending': '#ffc107',
            'approved': '#28a745',
            'rejected': '#dc3545'
        }
        color = colors.get(obj.verification_status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 11px; font-weight: bold;">{}</span>',
            color,
            obj.get_verification_status_display()
        )
    verification_status_badge.short_description = 'Status'

    def document_preview(self, obj):
        if obj.company_document:
            if obj.company_document.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                return format_html(
                    '<img src="{}" style="max-width: 200px; max-height: 200px;" />',
                    obj.company_document.url
                )
            else:
                return format_html(
                    '<a href="{}" target="_blank">📄 View Document</a>',
                    obj.company_document.url
                )
        return "No document uploaded"
    document_preview.short_description = 'Document Preview'

    def save_model(self, request, obj, form, change):
        # Auto-set verification details when status changes to approved
        if change and 'verification_status' in form.changed_data:
            if obj.verification_status == 'approved':
                obj.verified_by = request.user
                from django.utils import timezone
                obj.verified_at = timezone.now()
                # Update user verification status
                obj.user.is_verified = True
                obj.user.save()
            elif obj.verification_status in ['pending', 'rejected']:
                obj.user.is_verified = False
                obj.user.save()

        super().save_model(request, obj, form, change)

    actions = ['approve_traders_with_email', 'reject_traders_with_email']

    def approve_traders_with_email(self, request, queryset):
        """Approve traders and send credentials via email"""
        updated = 0
        for trader in queryset.filter(verification_status='pending'):
            # Generate secure password
            password = generate_secure_password()

            # Update trader profile
            trader.verification_status = 'approved'
            trader.verified_by = request.user
            trader.verified_at = timezone.now()
            trader.save()

            # Update user
            trader.user.is_verified = True
            trader.user.set_password(password)
            trader.user.save()

            # Send approval email with credentials
            self.send_approval_email(trader, password)
            updated += 1

        messages.success(
            request,
            f'{updated} trader(s) have been approved and credentials sent via email.'
        )
    approve_traders_with_email.short_description = 'Approve selected traders and send credentials'

    def reject_traders_with_email(self, request, queryset):
        """Reject traders and send notification email"""
        updated = 0
        for trader in queryset.filter(verification_status='pending'):
            trader.verification_status = 'rejected'
            trader.verified_by = request.user
            trader.verified_at = timezone.now()
            trader.user.is_verified = False
            trader.user.save()
            trader.save()

            # Send rejection email
            self.send_rejection_email(trader)
            updated += 1

        messages.warning(
            request,
            f'{updated} trader(s) have been rejected and notified via email.'
        )
    reject_traders_with_email.short_description = 'Reject selected traders and send notification'

    def send_approval_email(self, trader_profile, password):
        """Send approval email with credentials"""
        subject = 'Your Kinmel Ecommerce Trader Account Has Been Approved!'

        message = f"""
        Dear {trader_profile.user.get_full_name() or trader_profile.user.username},

        Congratulations! Your trader account for {trader_profile.company_name} has been approved.

        Your login credentials:
        Username: {trader_profile.user.username}
        Password: {password}

        Please log in to your account and change your password immediately for security.

        You can now:
        - Access your trader dashboard
        - Upload and manage products
        - Process orders
        - Update your company profile

        If you have any questions, please contact our support team.

        Welcome to Kinmel Ecommerce!

        Best regards,
        Kinmel Ecommerce Team
        """

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [trader_profile.user.email],
                fail_silently=False,
            )
        except Exception as e:
            print(f"Failed to send approval email: {e}")

    def send_rejection_email(self, trader_profile):
        """Send rejection email"""
        subject = 'Kinmel Ecommerce Trader Application Update'

        message = f"""
        Dear {trader_profile.user.get_full_name() or trader_profile.user.username},

        Thank you for your interest in becoming a trader on Kinmel Ecommerce.

        After reviewing your application for {trader_profile.company_name}, we regret to inform you that we cannot approve your trader account at this time.

        Reason: {trader_profile.verification_notes or 'Application does not meet our current requirements.'}

        You may resubmit your application with updated information if you believe this decision was made in error.

        If you have any questions, please contact our support team.

        Thank you for your understanding.

        Best regards,
        Kinmel Ecommerce Team
        """

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [trader_profile.user.email],
                fail_silently=False,
            )
        except Exception as e:
            print(f"Failed to send rejection email: {e}")

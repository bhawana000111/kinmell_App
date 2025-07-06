from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import TraderProfile

User = get_user_model()


@receiver(post_save, sender=User)
def create_trader_profile(sender, instance, created, **kwargs):
    """
    Automatically create a TraderProfile when a user with role 'trader' is created
    """
    if created and instance.role == 'trader':
        # Don't create profile here - let the registration view handle it
        # This prevents issues with incomplete data
        pass


@receiver(post_save, sender=TraderProfile)
def update_user_verification_status(sender, instance, **kwargs):
    """
    Update user verification status when trader profile verification changes
    """
    if instance.verification_status == 'approved':
        instance.user.is_verified = True
    else:
        instance.user.is_verified = False
    
    # Avoid recursion by checking if the user actually needs updating
    if instance.user.is_verified != (instance.verification_status == 'approved'):
        instance.user.save(update_fields=['is_verified'])

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
import logging

from orders.models import Order
from reviews.models import Review
from .services import RewardPointsService

logger = logging.getLogger(__name__)
User = get_user_model()


@receiver(post_save, sender=Order)
def award_purchase_points(sender, instance, created, **kwargs):
    """
    Award points when order is completed/delivered
    """
    if not created and instance.status == 'delivered' and instance.payment_status == 'paid':
        # Check if points were already awarded for this order
        from .models import RewardPointsTransaction
        existing = RewardPointsTransaction.objects.filter(
            account__user=instance.user,
            transaction_type='purchase',
            reference_id=str(instance.id)
        ).exists()
        
        if not existing:
            try:
                points_awarded = RewardPointsService.award_purchase_points(
                    user=instance.user,
                    order_amount=instance.total_amount,
                    order_id=instance.id
                )
                
                if points_awarded > 0:
                    logger.info(f"Awarded {points_awarded} points to {instance.user.username} for order {instance.order_number}")
                    
            except Exception as e:
                logger.error(f"Error awarding purchase points for order {instance.order_number}: {str(e)}")


@receiver(post_save, sender=Review)
def award_review_points(sender, instance, created, **kwargs):
    """
    Award points when user writes a review
    """
    if created:
        try:
            points_awarded = RewardPointsService.award_review_points(
                user=instance.user,
                review_id=instance.id
            )
            
            if points_awarded > 0:
                logger.info(f"Awarded {points_awarded} points to {instance.user.username} for writing a review")
                
        except Exception as e:
            logger.error(f"Error awarding review points for review {instance.id}: {str(e)}")


@receiver(post_save, sender=User)
def award_signup_bonus(sender, instance, created, **kwargs):
    """
    Award signup bonus when user is created
    """
    if created and instance.role == 'customer':
        try:
            points_awarded = RewardPointsService.award_signup_bonus(instance)
            
            if points_awarded > 0:
                logger.info(f"Awarded {points_awarded} signup bonus points to {instance.username}")
                
        except Exception as e:
            logger.error(f"Error awarding signup bonus for user {instance.username}: {str(e)}")

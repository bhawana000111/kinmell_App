from decimal import Decimal
from django.utils import timezone
from django.db import transaction, models
import logging

from .models import RewardPointsAccount, RewardPointsRule, RewardPointsTransaction, RewardPointsRedemption

logger = logging.getLogger(__name__)


class RewardPointsService:
    """
    Service for managing reward points
    """
    
    @staticmethod
    def get_or_create_account(user):
        """Get or create reward points account for user"""
        account, created = RewardPointsAccount.objects.get_or_create(
            user=user,
            defaults={'is_active': True}
        )
        return account
    
    @staticmethod
    def award_purchase_points(user, order_amount, order_id):
        """Award points for a purchase"""
        try:
            # Get active purchase rules
            purchase_rules = RewardPointsRule.objects.filter(
                rule_type='purchase',
                is_active=True,
                valid_from__lte=timezone.now()
            ).filter(
                models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=timezone.now())
            )
            
            account = RewardPointsService.get_or_create_account(user)
            total_points = 0
            
            for rule in purchase_rules:
                points = rule.calculate_points(order_amount)
                if points > 0:
                    account.add_points(
                        points=points,
                        transaction_type='purchase',
                        reference_id=str(order_id),
                        description=f"Purchase reward: ${order_amount} (Rule: {rule.name})"
                    )
                    total_points += points
                    
                    # Update rule usage
                    rule.current_uses += 1
                    rule.save()
            
            return total_points
            
        except Exception as e:
            logger.error(f"Error awarding purchase points: {str(e)}")
            return 0
    
    @staticmethod
    def award_signup_bonus(user):
        """Award signup bonus points"""
        try:
            signup_rules = RewardPointsRule.objects.filter(
                rule_type='signup',
                is_active=True,
                valid_from__lte=timezone.now()
            ).filter(
                models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=timezone.now())
            )
            
            account = RewardPointsService.get_or_create_account(user)
            total_points = 0
            
            for rule in signup_rules:
                # Check if user already received signup bonus from this rule
                existing = RewardPointsTransaction.objects.filter(
                    account=account,
                    transaction_type='signup_bonus',
                    description__contains=rule.name
                ).exists()
                
                if not existing:
                    points = rule.calculate_points()
                    if points > 0:
                        account.add_points(
                            points=points,
                            transaction_type='signup_bonus',
                            description=f"Welcome bonus (Rule: {rule.name})"
                        )
                        total_points += points
                        
                        # Update rule usage
                        rule.current_uses += 1
                        rule.save()
            
            return total_points
            
        except Exception as e:
            logger.error(f"Error awarding signup bonus: {str(e)}")
            return 0
    
    @staticmethod
    def award_review_points(user, review_id):
        """Award points for writing a review"""
        try:
            review_rules = RewardPointsRule.objects.filter(
                rule_type='review',
                is_active=True,
                valid_from__lte=timezone.now()
            ).filter(
                models.Q(valid_until__isnull=True) | models.Q(valid_until__gte=timezone.now())
            )
            
            account = RewardPointsService.get_or_create_account(user)
            total_points = 0
            
            for rule in review_rules:
                # Check usage limits per user
                if rule.max_uses_per_user:
                    user_usage = RewardPointsTransaction.objects.filter(
                        account=account,
                        transaction_type='review_bonus',
                        description__contains=rule.name
                    ).count()
                    
                    if user_usage >= rule.max_uses_per_user:
                        continue
                
                points = rule.calculate_points()
                if points > 0:
                    account.add_points(
                        points=points,
                        transaction_type='review_bonus',
                        reference_id=str(review_id),
                        description=f"Review reward (Rule: {rule.name})"
                    )
                    total_points += points
                    
                    # Update rule usage
                    rule.current_uses += 1
                    rule.save()
            
            return total_points
            
        except Exception as e:
            logger.error(f"Error awarding review points: {str(e)}")
            return 0
    
    @staticmethod
    def redeem_points_for_discount(user, points, order_value):
        """Redeem points for order discount"""
        try:
            account = RewardPointsService.get_or_create_account(user)
            
            if account.current_balance < points:
                return None, "Insufficient points balance"
            
            # Calculate discount value (e.g., 100 points = $1)
            discount_value = Decimal(points) / 100
            
            # Don't allow discount to exceed order value
            if discount_value > order_value:
                discount_value = order_value
                points = int(order_value * 100)  # Adjust points to match discount
            
            # Create redemption record
            redemption = RewardPointsRedemption.objects.create(
                user=user,
                redemption_type='discount',
                points_redeemed=points,
                value=discount_value,
                status='approved'
            )
            
            # Redeem points from account
            success = account.redeem_points(
                points=points,
                transaction_type='redemption',
                reference_id=str(redemption.id),
                description=f"Order discount redemption: ${discount_value}"
            )
            
            if success:
                return redemption, None
            else:
                redemption.delete()
                return None, "Failed to redeem points"
                
        except Exception as e:
            logger.error(f"Error redeeming points: {str(e)}")
            return None, "Redemption failed"
    
    @staticmethod
    def get_user_points_summary(user):
        """Get comprehensive points summary for user"""
        try:
            account = RewardPointsService.get_or_create_account(user)
            
            # Get recent transactions
            recent_transactions = RewardPointsTransaction.objects.filter(
                account=account
            )[:10]
            
            # Get redemption history
            redemptions = RewardPointsRedemption.objects.filter(
                user=user
            )[:5]
            
            return {
                'current_balance': account.current_balance,
                'total_earned': account.total_points_earned,
                'total_redeemed': account.total_points_redeemed,
                'recent_transactions': recent_transactions,
                'recent_redemptions': redemptions,
                'account_created': account.created_at
            }
            
        except Exception as e:
            logger.error(f"Error getting points summary: {str(e)}")
            return None
    
    @staticmethod
    def get_available_redemption_options(user):
        """Get available redemption options for user"""
        try:
            account = RewardPointsService.get_or_create_account(user)
            balance = account.current_balance
            
            options = []
            
            # Discount options (100 points = $1)
            if balance >= 100:
                max_discount = balance // 100
                for discount in [1, 5, 10, 25, 50]:
                    if discount <= max_discount:
                        options.append({
                            'type': 'discount',
                            'points_required': discount * 100,
                            'value': discount,
                            'description': f'${discount} off your order'
                        })
            
            # Free shipping (500 points)
            if balance >= 500:
                options.append({
                    'type': 'free_shipping',
                    'points_required': 500,
                    'value': 0,
                    'description': 'Free shipping on your order'
                })
            
            return options
            
        except Exception as e:
            logger.error(f"Error getting redemption options: {str(e)}")
            return []

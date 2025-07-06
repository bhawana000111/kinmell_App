import uuid
from django.db import models
from django.conf import settings
from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator


class RewardPointsAccount(models.Model):
    """
    Customer reward points account
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reward_account')
    total_points_earned = models.PositiveIntegerField(default=0)
    total_points_redeemed = models.PositiveIntegerField(default=0)
    current_balance = models.PositiveIntegerField(default=0)

    # Account status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reward_points_accounts'

    def __str__(self):
        return f"{self.user.username} - {self.current_balance} points"

    def add_points(self, points, transaction_type, reference_id=None, description=""):
        """Add points to account"""
        if points > 0:
            self.total_points_earned += points
            self.current_balance += points
            self.save()

            # Create transaction record
            RewardPointsTransaction.objects.create(
                account=self,
                transaction_type=transaction_type,
                points=points,
                balance_after=self.current_balance,
                reference_id=reference_id,
                description=description
            )
            return True
        return False

    def redeem_points(self, points, transaction_type, reference_id=None, description=""):
        """Redeem points from account"""
        if points > 0 and self.current_balance >= points:
            self.total_points_redeemed += points
            self.current_balance -= points
            self.save()

            # Create transaction record
            RewardPointsTransaction.objects.create(
                account=self,
                transaction_type=transaction_type,
                points=-points,  # Negative for redemption
                balance_after=self.current_balance,
                reference_id=reference_id,
                description=description
            )
            return True
        return False


class RewardPointsTransaction(models.Model):
    """
    Track all reward points transactions
    """
    TRANSACTION_TYPES = [
        ('purchase', 'Purchase Reward'),
        ('signup_bonus', 'Signup Bonus'),
        ('referral_bonus', 'Referral Bonus'),
        ('review_bonus', 'Review Bonus'),
        ('birthday_bonus', 'Birthday Bonus'),
        ('redemption', 'Points Redemption'),
        ('expiry', 'Points Expiry'),
        ('adjustment', 'Manual Adjustment'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(RewardPointsAccount, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    points = models.IntegerField(help_text='Positive for earning, negative for redemption')
    balance_after = models.PositiveIntegerField()

    # Reference information
    reference_id = models.CharField(max_length=200, blank=True, null=True, help_text='Order ID, Review ID, etc.')
    description = models.TextField(blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reward_points_transactions'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.account.user.username} - {self.points} points ({self.get_transaction_type_display()})"


class RewardPointsRule(models.Model):
    """
    Rules for earning reward points
    """
    RULE_TYPES = [
        ('purchase', 'Purchase Amount'),
        ('signup', 'Account Signup'),
        ('referral', 'Referral'),
        ('review', 'Product Review'),
        ('birthday', 'Birthday'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    rule_type = models.CharField(max_length=20, choices=RULE_TYPES)
    is_active = models.BooleanField(default=True)

    # Purchase rules
    points_per_dollar = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
        help_text='Points earned per dollar spent'
    )
    minimum_purchase_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        validators=[MinValueValidator(0)]
    )

    # Fixed point rules (signup, referral, review, birthday)
    fixed_points = models.PositiveIntegerField(default=0)

    # Validity
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField(null=True, blank=True)

    # Usage limits
    max_uses_per_user = models.PositiveIntegerField(null=True, blank=True, help_text='Null = unlimited')
    max_total_uses = models.PositiveIntegerField(null=True, blank=True, help_text='Null = unlimited')
    current_uses = models.PositiveIntegerField(default=0)

    # Metadata
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_reward_rules')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reward_points_rules'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.get_rule_type_display()})"

    def is_valid(self):
        """Check if rule is currently valid"""
        from django.utils import timezone
        now = timezone.now()
        return (
            self.is_active and
            self.valid_from <= now and
            (self.valid_until is None or now <= self.valid_until) and
            (self.max_total_uses is None or self.current_uses < self.max_total_uses)
        )

    def calculate_points(self, amount=None):
        """Calculate points based on rule type and amount"""
        if not self.is_valid():
            return 0

        if self.rule_type == 'purchase' and amount:
            if amount >= self.minimum_purchase_amount:
                return int(amount * self.points_per_dollar)
        else:
            return self.fixed_points

        return 0


class RewardPointsRedemption(models.Model):
    """
    Track reward points redemptions
    """
    REDEMPTION_TYPES = [
        ('discount', 'Order Discount'),
        ('free_shipping', 'Free Shipping'),
        ('gift_card', 'Gift Card'),
        ('product', 'Free Product'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('redeemed', 'Redeemed'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='point_redemptions')
    redemption_type = models.CharField(max_length=20, choices=REDEMPTION_TYPES)
    points_redeemed = models.PositiveIntegerField()
    value = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Reference information
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, null=True, blank=True, related_name='point_redemptions')
    reference_code = models.CharField(max_length=50, blank=True, help_text='Gift card code, etc.')

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    redeemed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'reward_points_redemptions'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.points_redeemed} points for ${self.value}"

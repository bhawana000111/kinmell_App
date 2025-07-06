from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class Notification(models.Model):
    """
    User notifications system
    """
    NOTIFICATION_TYPES = [
        ('order_confirmed', 'Order Confirmed'),
        ('order_shipped', 'Order Shipped'),
        ('order_delivered', 'Order Delivered'),
        ('order_cancelled', 'Order Cancelled'),
        ('product_back_in_stock', 'Product Back in Stock'),
        ('price_drop', 'Price Drop Alert'),
        ('review_response', 'Review Response'),
        ('question_answered', 'Question Answered'),
        ('wishlist_item_sale', 'Wishlist Item on Sale'),
        ('account_update', 'Account Update'),
        ('security_alert', 'Security Alert'),
        ('promotional', 'Promotional'),
        ('system', 'System Notification'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    # Optional related objects
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    
    # Status
    is_read = models.BooleanField(default=False)
    is_sent_email = models.BooleanField(default=False)
    is_sent_sms = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Action URL (optional)
    action_url = models.URLField(blank=True, help_text="URL to redirect when notification is clicked")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user.username}"

    def mark_as_read(self):
        if not self.is_read:
            from django.utils import timezone
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class NotificationPreference(models.Model):
    """
    User notification preferences
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences')
    
    # Email preferences
    email_order_updates = models.BooleanField(default=True)
    email_promotional = models.BooleanField(default=True)
    email_price_alerts = models.BooleanField(default=True)
    email_stock_alerts = models.BooleanField(default=True)
    email_review_responses = models.BooleanField(default=True)
    email_security_alerts = models.BooleanField(default=True)
    
    # SMS preferences (if SMS is implemented)
    sms_order_updates = models.BooleanField(default=False)
    sms_security_alerts = models.BooleanField(default=False)
    
    # Push notification preferences (for mobile app)
    push_order_updates = models.BooleanField(default=True)
    push_promotional = models.BooleanField(default=False)
    push_price_alerts = models.BooleanField(default=True)
    push_stock_alerts = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Notification preferences for {self.user.username}"


class PriceAlert(models.Model):
    """
    Price drop alerts for products
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='price_alerts')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='price_alerts')
    variant = models.ForeignKey('products.ProductVariant', on_delete=models.CASCADE, null=True, blank=True, related_name='price_alerts')
    target_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    is_triggered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    triggered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ['user', 'product', 'variant']

    def __str__(self):
        variant_info = f" ({self.variant})" if self.variant else ""
        return f"Price alert for {self.product.title}{variant_info} at ${self.target_price}"

    @property
    def current_price(self):
        if self.variant:
            return self.variant.effective_price
        return self.product.price

    def check_and_trigger(self):
        """Check if current price meets target and trigger alert"""
        if self.is_active and not self.is_triggered and self.current_price <= self.target_price:
            from django.utils import timezone
            self.is_triggered = True
            self.triggered_at = timezone.now()
            self.save()
            
            # Create notification
            Notification.objects.create(
                user=self.user,
                notification_type='price_drop',
                title=f'Price Drop Alert!',
                message=f'{self.product.title} is now available for ${self.current_price}',
                product=self.product,
                action_url=self.product.get_absolute_url() if hasattr(self.product, 'get_absolute_url') else ''
            )
            return True
        return False


class StockAlert(models.Model):
    """
    Back in stock alerts
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stock_alerts')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='stock_alerts')
    variant = models.ForeignKey('products.ProductVariant', on_delete=models.CASCADE, null=True, blank=True, related_name='stock_alerts')
    is_active = models.BooleanField(default=True)
    is_triggered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    triggered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ['user', 'product', 'variant']

    def __str__(self):
        variant_info = f" ({self.variant})" if self.variant else ""
        return f"Stock alert for {self.product.title}{variant_info}"

    def check_and_trigger(self):
        """Check if item is back in stock and trigger alert"""
        is_in_stock = self.variant.is_in_stock if self.variant else self.product.is_in_stock
        
        if self.is_active and not self.is_triggered and is_in_stock:
            from django.utils import timezone
            self.is_triggered = True
            self.triggered_at = timezone.now()
            self.save()
            
            # Create notification
            Notification.objects.create(
                user=self.user,
                notification_type='product_back_in_stock',
                title=f'Back in Stock!',
                message=f'{self.product.title} is now available',
                product=self.product,
                action_url=self.product.get_absolute_url() if hasattr(self.product, 'get_absolute_url') else ''
            )
            return True
        return False

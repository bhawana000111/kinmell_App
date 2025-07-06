from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class Wishlist(models.Model):
    """
    User wishlist for saving favorite products
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wishlist')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Wishlist for {self.user.username}"

    @property
    def total_items(self):
        return self.items.count()


class WishlistItem(models.Model):
    """
    Items in user wishlist
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='wishlist_items')
    variant = models.ForeignKey('products.ProductVariant', on_delete=models.CASCADE, null=True, blank=True, related_name='wishlist_items')
    added_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, help_text="Personal notes about this item")

    class Meta:
        unique_together = ['wishlist', 'product', 'variant']
        ordering = ['-added_at']

    def __str__(self):
        variant_info = f" ({self.variant})" if self.variant else ""
        return f"{self.product.title}{variant_info}"

    @property
    def current_price(self):
        """Get current price (may have changed since adding to wishlist)"""
        if self.variant:
            return self.variant.effective_price
        return self.product.price

    @property
    def is_available(self):
        """Check if item is still available"""
        if self.variant:
            return self.variant.is_active and self.variant.is_in_stock
        return self.product.is_active and self.product.is_in_stock


class WishlistShare(models.Model):
    """
    Share wishlist with others (like Amazon's wishlist sharing)
    """
    PRIVACY_CHOICES = [
        ('private', 'Private'),
        ('public', 'Public'),
        ('shared', 'Shared with specific people'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wishlist = models.OneToOneField(Wishlist, on_delete=models.CASCADE, related_name='share_settings')
    privacy = models.CharField(max_length=20, choices=PRIVACY_CHOICES, default='private')
    share_token = models.CharField(max_length=100, unique=True, blank=True)
    allow_purchases = models.BooleanField(default=True, help_text="Allow others to purchase items from this wishlist")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Share settings for {self.wishlist.user.username}'s wishlist"

    def save(self, *args, **kwargs):
        if not self.share_token:
            self.share_token = uuid.uuid4().hex
        super().save(*args, **kwargs)


class ComparisonList(models.Model):
    """
    Product comparison list
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comparison_lists')
    name = models.CharField(max_length=200, default="My Comparison")
    products = models.ManyToManyField('products.Product', related_name='comparison_lists')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.name} by {self.user.username}"

    @property
    def product_count(self):
        return self.products.count()


class RecentlyViewed(models.Model):
    """
    Track recently viewed products
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recently_viewed')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='recent_views')
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'product']
        ordering = ['-viewed_at']

    def __str__(self):
        return f"{self.user.username} viewed {self.product.title}"

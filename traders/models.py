from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.utils.text import slugify
import uuid


def shop_logo_upload_path(instance, filename):
    """Generate upload path for shop logos"""
    return f'shop_logos/{instance.id}/{filename}'


def shop_banner_upload_path(instance, filename):
    """Generate upload path for shop banners"""
    return f'shop_banners/{instance.id}/{filename}'


class Shop(models.Model):
    """
    Shop model for multi-vendor marketplace functionality
    Each approved trader can have their own shop
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Link to trader profile
    trader_profile = models.OneToOneField(
        'accounts.TraderProfile',
        on_delete=models.CASCADE,
        related_name='shop'
    )

    # Shop basic information
    shop_name = models.CharField(
        max_length=255,
        help_text='Display name for the shop'
    )

    slug = models.SlugField(
        max_length=255,
        unique=True,
        help_text='URL-friendly shop identifier'
    )

    description = models.TextField(
        blank=True,
        null=True,
        help_text='Shop description and about information'
    )

    # Shop branding
    logo = models.ImageField(
        upload_to=shop_logo_upload_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])
        ],
        help_text='Shop logo image'
    )

    banner = models.ImageField(
        upload_to=shop_banner_upload_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])
        ],
        help_text='Shop banner image'
    )

    # Contact information
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text='Shop contact phone number'
    )

    email = models.EmailField(
        blank=True,
        null=True,
        help_text='Shop contact email'
    )

    address = models.TextField(
        blank=True,
        null=True,
        help_text='Shop physical address'
    )

    # Shop settings
    is_active = models.BooleanField(
        default=True,
        help_text='Whether the shop is active and visible'
    )

    is_featured = models.BooleanField(
        default=False,
        help_text='Featured shops appear prominently on the site'
    )

    # Business hours
    business_hours = models.TextField(
        blank=True,
        null=True,
        help_text='Shop business hours information'
    )

    # Social media links
    website_url = models.URLField(
        blank=True,
        null=True,
        help_text='Shop website URL'
    )

    facebook_url = models.URLField(
        blank=True,
        null=True,
        help_text='Facebook page URL'
    )

    instagram_url = models.URLField(
        blank=True,
        null=True,
        help_text='Instagram profile URL'
    )

    twitter_url = models.URLField(
        blank=True,
        null=True,
        help_text='Twitter profile URL'
    )

    # Shop statistics (calculated fields)
    total_products = models.PositiveIntegerField(
        default=0,
        help_text='Total number of products in shop'
    )

    total_orders = models.PositiveIntegerField(
        default=0,
        help_text='Total number of orders processed'
    )

    average_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00,
        help_text='Average shop rating based on reviews'
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'shops'
        verbose_name = 'Shop'
        verbose_name_plural = 'Shops'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.shop_name} - {self.trader_profile.company_name}"

    def save(self, *args, **kwargs):
        # Auto-generate slug from shop name if not provided
        if not self.slug:
            base_slug = slugify(self.shop_name)
            slug = base_slug
            counter = 1
            while Shop.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        super().save(*args, **kwargs)

    @property
    def is_verified(self):
        """Check if the associated trader is verified"""
        return self.trader_profile.is_approved

    @property
    def owner_name(self):
        """Get the shop owner's name"""
        return self.trader_profile.user.get_full_name() or self.trader_profile.user.username

    @property
    def product_count(self):
        """Get current product count"""
        return self.products.filter(is_active=True).count()

    def update_statistics(self):
        """Update shop statistics"""
        from orders.models import OrderItem
        from reviews.models import Review

        # Update product count
        self.total_products = self.products.filter(is_active=True).count()

        # Update order count
        self.total_orders = OrderItem.objects.filter(
            product__shop=self
        ).values('order').distinct().count()

        # Update average rating based on product reviews
        product_reviews = Review.objects.filter(
            product__shop=self,
            is_approved=True
        )

        if product_reviews.exists():
            total_rating = sum(review.rating for review in product_reviews)
            self.average_rating = total_rating / product_reviews.count()
        else:
            self.average_rating = 0.00

        self.save()


class ShopFollower(models.Model):
    """
    Track customers who follow shops
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='followers')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followed_shops')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['shop', 'user']
        db_table = 'shop_followers'
        verbose_name = 'Shop Follower'
        verbose_name_plural = 'Shop Followers'

    def __str__(self):
        return f"{self.user.username} follows {self.shop.shop_name}"

from django.contrib import admin
from django.utils.html import format_html
from .models import Wishlist, WishlistItem, WishlistShare, ComparisonList, RecentlyViewed


class WishlistItemInline(admin.TabularInline):
    model = WishlistItem
    extra = 0
    fields = ['product', 'variant', 'notes', 'current_price', 'is_available', 'added_at']
    readonly_fields = ['current_price', 'is_available', 'added_at']


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['user', 'total_items', 'created_at', 'updated_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['total_items', 'created_at', 'updated_at']
    inlines = [WishlistItemInline]

    def has_add_permission(self, request):
        return False  # Wishlists are created automatically


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = [
        'wishlist_user', 'product', 'variant', 'current_price', 
        'is_available', 'added_at'
    ]
    list_filter = ['added_at', 'product__category']
    search_fields = ['wishlist__user__username', 'product__title', 'notes']
    readonly_fields = ['current_price', 'is_available', 'added_at']

    def wishlist_user(self, obj):
        return obj.wishlist.user.username
    wishlist_user.short_description = 'User'


@admin.register(WishlistShare)
class WishlistShareAdmin(admin.ModelAdmin):
    list_display = ['wishlist_user', 'privacy', 'allow_purchases', 'share_token', 'created_at']
    list_filter = ['privacy', 'allow_purchases', 'created_at']
    search_fields = ['wishlist__user__username', 'share_token']
    readonly_fields = ['share_token', 'created_at', 'updated_at']

    def wishlist_user(self, obj):
        return obj.wishlist.user.username
    wishlist_user.short_description = 'User'


@admin.register(ComparisonList)
class ComparisonListAdmin(admin.ModelAdmin):
    list_display = ['user', 'name', 'product_count', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'name']
    filter_horizontal = ['products']
    readonly_fields = ['product_count', 'created_at', 'updated_at']


@admin.register(RecentlyViewed)
class RecentlyViewedAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'viewed_at']
    list_filter = ['viewed_at', 'product__category']
    search_fields = ['user__username', 'product__title']
    readonly_fields = ['viewed_at']

    def has_add_permission(self, request):
        return False  # These are created automatically

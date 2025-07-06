from django.contrib import admin
from .models import Shop, ShopFollower


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    """
    Shop Admin for managing trader shops
    """
    list_display = (
        'shop_name',
        'trader_company',
        'trader_username',
        'is_active',
        'is_featured',
        'total_products',
        'average_rating',
        'created_at'
    )

    list_filter = ('is_active', 'is_featured', 'created_at')
    search_fields = (
        'shop_name',
        'trader_profile__company_name',
        'trader_profile__user__username',
        'description'
    )

    readonly_fields = ('slug', 'total_products', 'total_orders', 'average_rating', 'created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'trader_profile',
                'shop_name',
                'slug',
                'description'
            )
        }),
        ('Branding', {
            'fields': ('logo', 'banner')
        }),
        ('Contact Information', {
            'fields': (
                'phone_number',
                'email',
                'address'
            )
        }),
        ('Settings', {
            'fields': (
                'is_active',
                'is_featured',
                'business_hours'
            )
        }),
        ('Social Media', {
            'fields': (
                'website_url',
                'facebook_url',
                'instagram_url',
                'twitter_url'
            ),
            'classes': ('collapse',)
        }),
        ('Statistics', {
            'fields': (
                'total_products',
                'total_orders',
                'average_rating'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def trader_company(self, obj):
        return obj.trader_profile.company_name
    trader_company.short_description = 'Company'

    def trader_username(self, obj):
        return obj.trader_profile.user.username
    trader_username.short_description = 'Username'

    actions = ['activate_shops', 'deactivate_shops', 'feature_shops', 'unfeature_shops']

    def activate_shops(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} shop(s) have been activated.')
    activate_shops.short_description = 'Activate selected shops'

    def deactivate_shops(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} shop(s) have been deactivated.')
    deactivate_shops.short_description = 'Deactivate selected shops'

    def feature_shops(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f'{updated} shop(s) have been featured.')
    feature_shops.short_description = 'Feature selected shops'

    def unfeature_shops(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f'{updated} shop(s) have been unfeatured.')
    unfeature_shops.short_description = 'Unfeature selected shops'


@admin.register(ShopFollower)
class ShopFollowerAdmin(admin.ModelAdmin):
    """
    Shop Follower Admin
    """
    list_display = ('user', 'shop', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'shop__shop_name')
    readonly_fields = ('created_at',)

from django.contrib import admin
from django.utils.html import format_html
from .models import RewardPointsAccount, RewardPointsTransaction, RewardPointsRule, RewardPointsRedemption


@admin.register(RewardPointsAccount)
class RewardPointsAccountAdmin(admin.ModelAdmin):
    list_display = ['user', 'current_balance', 'total_points_earned', 'total_points_redeemed', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['id', 'created_at', 'updated_at']

    fieldsets = (
        ('Account Information', {
            'fields': ('id', 'user', 'is_active')
        }),
        ('Points Summary', {
            'fields': ('current_balance', 'total_points_earned', 'total_points_redeemed')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(RewardPointsTransaction)
class RewardPointsTransactionAdmin(admin.ModelAdmin):
    list_display = ['user', 'transaction_type', 'points', 'balance_after', 'reference_id', 'created_at']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['account__user__username', 'reference_id', 'description']
    readonly_fields = ['created_at']

    def user(self, obj):
        return obj.account.user.username
    user.short_description = 'User'

    fieldsets = (
        ('Transaction Details', {
            'fields': ('account', 'transaction_type', 'points', 'balance_after')
        }),
        ('Reference Information', {
            'fields': ('reference_id', 'description')
        }),
        ('Timestamp', {
            'fields': ('created_at',)
        }),
    )


@admin.register(RewardPointsRule)
class RewardPointsRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'rule_type', 'points_display', 'is_active', 'current_uses', 'valid_until']
    list_filter = ['rule_type', 'is_active', 'valid_from', 'valid_until']
    search_fields = ['name']
    readonly_fields = ['current_uses', 'created_at', 'updated_at']

    def points_display(self, obj):
        if obj.rule_type == 'purchase':
            return f"{obj.points_per_dollar} pts/$"
        else:
            return f"{obj.fixed_points} pts"
    points_display.short_description = 'Points'

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'rule_type', 'is_active')
        }),
        ('Purchase Rules', {
            'fields': ('points_per_dollar', 'minimum_purchase_amount'),
            'classes': ('collapse',)
        }),
        ('Fixed Point Rules', {
            'fields': ('fixed_points',),
            'classes': ('collapse',)
        }),
        ('Validity Period', {
            'fields': ('valid_from', 'valid_until')
        }),
        ('Usage Limits', {
            'fields': ('max_uses_per_user', 'max_total_uses', 'current_uses')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # If creating new rule
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(RewardPointsRedemption)
class RewardPointsRedemptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'redemption_type', 'points_redeemed', 'value', 'status', 'created_at']
    list_filter = ['redemption_type', 'status', 'created_at']
    search_fields = ['user__username', 'reference_code']
    readonly_fields = ['created_at', 'redeemed_at']

    fieldsets = (
        ('Redemption Details', {
            'fields': ('user', 'redemption_type', 'points_redeemed', 'value', 'status')
        }),
        ('Reference Information', {
            'fields': ('order', 'reference_code')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'redeemed_at', 'expires_at'),
            'classes': ('collapse',)
        }),
    )

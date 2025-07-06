from django.contrib import admin
from django.utils.html import format_html
from .models import Notification, NotificationPreference, PriceAlert, StockAlert


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'notification_type', 'title', 'is_read', 'is_sent_email', 
        'created_at', 'read_at'
    ]
    list_filter = [
        'notification_type', 'is_read', 'is_sent_email', 'is_sent_sms', 'created_at'
    ]
    search_fields = ['user__username', 'title', 'message']
    readonly_fields = ['created_at', 'read_at']
    list_editable = ['is_sent_email']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Notification Details', {
            'fields': ('user', 'notification_type', 'title', 'message')
        }),
        ('Related Objects', {
            'fields': ('product', 'order'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_read', 'is_sent_email', 'is_sent_sms')
        }),
        ('Action', {
            'fields': ('action_url',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'read_at'),
            'classes': ('collapse',)
        })
    )

    actions = ['mark_as_read', 'mark_as_unread', 'mark_email_sent']

    def mark_as_read(self, request, queryset):
        from django.utils import timezone
        updated = 0
        for notification in queryset.filter(is_read=False):
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save()
            updated += 1
        self.message_user(request, f'{updated} notifications marked as read.')
    mark_as_read.short_description = 'Mark as read'

    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False, read_at=None)
        self.message_user(request, f'{updated} notifications marked as unread.')
    mark_as_unread.short_description = 'Mark as unread'

    def mark_email_sent(self, request, queryset):
        updated = queryset.update(is_sent_email=True)
        self.message_user(request, f'{updated} notifications marked as email sent.')
    mark_email_sent.short_description = 'Mark email as sent'


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'email_order_updates', 'email_promotional', 'email_price_alerts',
        'sms_order_updates', 'push_order_updates', 'created_at'
    ]
    list_filter = [
        'email_order_updates', 'email_promotional', 'email_price_alerts',
        'sms_order_updates', 'push_order_updates', 'created_at'
    ]
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Email Preferences', {
            'fields': (
                'email_order_updates', 'email_promotional', 'email_price_alerts',
                'email_stock_alerts', 'email_review_responses', 'email_security_alerts'
            )
        }),
        ('SMS Preferences', {
            'fields': ('sms_order_updates', 'sms_security_alerts'),
            'classes': ('collapse',)
        }),
        ('Push Notification Preferences', {
            'fields': (
                'push_order_updates', 'push_promotional', 'push_price_alerts', 'push_stock_alerts'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def has_add_permission(self, request):
        return False  # Created automatically with user


@admin.register(PriceAlert)
class PriceAlertAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'product', 'variant', 'target_price', 'current_price',
        'is_active', 'is_triggered', 'created_at'
    ]
    list_filter = ['is_active', 'is_triggered', 'created_at', 'product__category']
    search_fields = ['user__username', 'product__title']
    readonly_fields = ['current_price', 'triggered_at']

    def current_price_display(self, obj):
        current = obj.current_price
        target = obj.target_price
        if current <= target:
            return format_html('<span style="color: green;">${}</span>', current)
        else:
            return format_html('<span style="color: red;">${}</span>', current)
    current_price_display.short_description = 'Current Price'

    actions = ['activate_alerts', 'deactivate_alerts', 'check_and_trigger']

    def activate_alerts(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} price alerts activated.')
    activate_alerts.short_description = 'Activate selected alerts'

    def deactivate_alerts(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} price alerts deactivated.')
    deactivate_alerts.short_description = 'Deactivate selected alerts'

    def check_and_trigger(self, request, queryset):
        triggered = 0
        for alert in queryset:
            if alert.check_and_trigger():
                triggered += 1
        self.message_user(request, f'{triggered} price alerts triggered.')
    check_and_trigger.short_description = 'Check and trigger alerts'


@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'product', 'variant', 'is_active', 'is_triggered', 
        'created_at', 'triggered_at'
    ]
    list_filter = ['is_active', 'is_triggered', 'created_at', 'product__category']
    search_fields = ['user__username', 'product__title']
    readonly_fields = ['triggered_at']

    actions = ['activate_alerts', 'deactivate_alerts', 'check_and_trigger']

    def activate_alerts(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} stock alerts activated.')
    activate_alerts.short_description = 'Activate selected alerts'

    def deactivate_alerts(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} stock alerts deactivated.')
    deactivate_alerts.short_description = 'Deactivate selected alerts'

    def check_and_trigger(self, request, queryset):
        triggered = 0
        for alert in queryset:
            if alert.check_and_trigger():
                triggered += 1
        self.message_user(request, f'{triggered} stock alerts triggered.')
    check_and_trigger.short_description = 'Check and trigger alerts'

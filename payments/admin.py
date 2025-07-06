from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order_number', 'user', 'payment_method', 'amount', 'status', 'created_at']
    list_filter = ['payment_method', 'status', 'created_at']
    search_fields = ['order__order_number', 'user__username', 'user__email', 'transaction_id']
    readonly_fields = ['id', 'created_at', 'updated_at', 'completed_at', 'gateway_response']

    def order_number(self, obj):
        return obj.order.order_number
    order_number.short_description = 'Order Number'

    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'order', 'user', 'payment_method', 'amount', 'currency', 'status')
        }),
        ('PayPal Details', {
            'fields': ('paypal_payment_id', 'paypal_payer_id', 'paypal_payment_token', 'transaction_id'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
        ('Gateway Response', {
            'fields': ('gateway_response',),
            'classes': ('collapse',)
        }),
    )


# Coupon and CouponUsage are already registered in orders.admin

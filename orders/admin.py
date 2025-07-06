from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import Sum
from .models import (
    ShippingAddress, Cart, CartItem, Order, OrderItem, 
    OrderStatusHistory, Coupon, CouponUsage
)


@admin.register(ShippingAddress)
class ShippingAddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'full_name', 'city', 'state', 'country', 'is_default', 'created_at']
    list_filter = ['country', 'state', 'is_default', 'created_at']
    search_fields = ['user__username', 'user__email', 'full_name', 'city', 'postal_code']
    readonly_fields = ['created_at', 'updated_at']


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['unit_price', 'total_price', 'added_at']
    fields = ['product', 'variant', 'quantity', 'unit_price', 'total_price', 'added_at']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'total_items', 'subtotal', 'created_at', 'updated_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['total_items', 'subtotal', 'total_weight', 'created_at', 'updated_at']
    inlines = [CartItemInline]

    def has_add_permission(self, request):
        return False  # Carts are created automatically


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart_user', 'product', 'variant', 'quantity', 'unit_price', 'total_price', 'added_at']
    list_filter = ['added_at', 'product__category']
    search_fields = ['cart__user__username', 'product__title']
    readonly_fields = ['unit_price', 'total_price', 'total_weight']

    def cart_user(self, obj):
        return obj.cart.user.username
    cart_user.short_description = 'User'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_title', 'product_sku', 'variant_info', 'unit_price', 'total_price', 'created_at']
    fields = ['product', 'variant', 'product_title', 'quantity', 'unit_price', 'total_price']


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ['status', 'notes', 'changed_by', 'created_at']
    fields = ['status', 'notes', 'changed_by', 'created_at']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_number', 'user', 'status', 'payment_status', 'total_amount', 
        'total_items', 'created_at', 'shipped_at'
    ]
    list_filter = [
        'status', 'payment_status', 'shipping_method', 'payment_method', 
        'created_at', 'shipped_at', 'delivered_at'
    ]
    search_fields = [
        'order_number', 'user__username', 'user__email', 'tracking_number',
        'shipping_address__full_name', 'payment_reference'
    ]
    readonly_fields = [
        'order_number', 'subtotal', 'total_amount', 'total_items', 
        'created_at', 'updated_at'
    ]
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'user', 'status', 'payment_status')
        }),
        ('Pricing', {
            'fields': ('subtotal', 'tax_amount', 'shipping_cost', 'discount_amount', 'total_amount')
        }),
        ('Shipping', {
            'fields': ('shipping_address', 'shipping_method', 'tracking_number')
        }),
        ('Payment', {
            'fields': ('payment_method', 'payment_reference')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'shipped_at', 'delivered_at'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('customer_notes', 'admin_notes'),
            'classes': ('collapse',)
        })
    )

    actions = ['mark_as_processing', 'mark_as_shipped', 'mark_as_delivered', 'mark_as_cancelled']

    def mark_as_processing(self, request, queryset):
        updated = 0
        for order in queryset:
            if order.status == 'pending':
                order.status = 'processing'
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='processing',
                    notes='Status changed by admin',
                    changed_by=request.user
                )
                updated += 1
        self.message_user(request, f'{updated} orders marked as processing.')
    mark_as_processing.short_description = 'Mark as processing'

    def mark_as_shipped(self, request, queryset):
        from django.utils import timezone
        updated = 0
        for order in queryset:
            if order.status in ['pending', 'processing']:
                order.status = 'shipped'
                order.shipped_at = timezone.now()
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='shipped',
                    notes='Status changed by admin',
                    changed_by=request.user
                )
                updated += 1
        self.message_user(request, f'{updated} orders marked as shipped.')
    mark_as_shipped.short_description = 'Mark as shipped'

    def mark_as_delivered(self, request, queryset):
        from django.utils import timezone
        updated = 0
        for order in queryset:
            if order.status == 'shipped':
                order.status = 'delivered'
                order.delivered_at = timezone.now()
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='delivered',
                    notes='Status changed by admin',
                    changed_by=request.user
                )
                updated += 1
        self.message_user(request, f'{updated} orders marked as delivered.')
    mark_as_delivered.short_description = 'Mark as delivered'

    def mark_as_cancelled(self, request, queryset):
        updated = 0
        for order in queryset:
            if order.can_be_cancelled:
                order.status = 'cancelled'
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='cancelled',
                    notes='Status changed by admin',
                    changed_by=request.user
                )
                updated += 1
        self.message_user(request, f'{updated} orders cancelled.')
    mark_as_cancelled.short_description = 'Cancel orders'


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = [
        'order_number', 'product_title', 'variant_info', 'quantity', 
        'unit_price', 'total_price', 'created_at'
    ]
    list_filter = ['created_at', 'product__category']
    search_fields = ['order__order_number', 'product_title', 'product_sku']
    readonly_fields = ['product_title', 'product_sku', 'variant_info', 'total_price', 'created_at']

    def order_number(self, obj):
        return obj.order.order_number
    order_number.short_description = 'Order'

    def has_add_permission(self, request):
        return False


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'status', 'changed_by', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['order__order_number', 'notes']
    readonly_fields = ['order', 'status', 'notes', 'changed_by', 'created_at']

    def order_number(self, obj):
        return obj.order.order_number
    order_number.short_description = 'Order'

    def has_add_permission(self, request):
        return False


class CouponUsageInline(admin.TabularInline):
    model = CouponUsage
    extra = 0
    readonly_fields = ['user', 'order', 'discount_amount', 'used_at']
    fields = ['user', 'order', 'discount_amount', 'used_at']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = [
        'code', 'name', 'discount_type', 'discount_value', 'used_count', 
        'usage_limit', 'is_valid_now', 'valid_from', 'valid_until'
    ]
    list_filter = ['discount_type', 'is_active', 'valid_from', 'valid_until']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['used_count', 'is_valid']
    inlines = [CouponUsageInline]
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'description')
        }),
        ('Discount Settings', {
            'fields': ('discount_type', 'discount_value', 'maximum_discount')
        }),
        ('Usage Limits', {
            'fields': ('usage_limit', 'usage_limit_per_user', 'used_count')
        }),
        ('Conditions', {
            'fields': ('minimum_amount',)
        }),
        ('Validity', {
            'fields': ('valid_from', 'valid_until', 'is_active', 'is_valid')
        })
    )

    def is_valid_now(self, obj):
        if obj.is_valid:
            return format_html('<span style="color: green;">✓ Valid</span>')
        else:
            return format_html('<span style="color: red;">✗ Invalid</span>')
    is_valid_now.short_description = 'Status'


@admin.register(CouponUsage)
class CouponUsageAdmin(admin.ModelAdmin):
    list_display = ['coupon_code', 'user', 'order_number', 'discount_amount', 'used_at']
    list_filter = ['used_at', 'coupon__discount_type']
    search_fields = ['coupon__code', 'user__username', 'order__order_number']
    readonly_fields = ['coupon', 'user', 'order', 'discount_amount', 'used_at']

    def coupon_code(self, obj):
        return obj.coupon.code
    coupon_code.short_description = 'Coupon'

    def order_number(self, obj):
        return obj.order.order_number
    order_number.short_description = 'Order'

    def has_add_permission(self, request):
        return False

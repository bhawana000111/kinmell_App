from rest_framework import serializers
from django.contrib.auth import get_user_model
from decimal import Decimal
from .models import (
    ShippingAddress, Cart, CartItem, Order, OrderItem, 
    OrderStatusHistory, Coupon, CouponUsage
)
from products.serializers import ProductListSerializer

User = get_user_model()


class ShippingAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShippingAddress
        fields = [
            'id', 'full_name', 'company', 'address_line_1', 'address_line_2',
            'city', 'state', 'postal_code', 'country', 'phone', 'is_default',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.UUIDField(write_only=True)
    variant_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_price = serializers.ReadOnlyField()
    total_price = serializers.ReadOnlyField()
    total_weight = serializers.ReadOnlyField()

    class Meta:
        model = CartItem
        fields = [
            'id', 'product', 'product_id', 'variant', 'variant_id', 
            'quantity', 'unit_price', 'total_price', 'total_weight',
            'added_at', 'updated_at'
        ]
        read_only_fields = ['id', 'added_at', 'updated_at']

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0")
        return value

    def validate(self, data):
        from products.models import Product, ProductVariant
        
        # Validate product exists and is available
        try:
            product = Product.objects.get(
                id=data['product_id'], 
                is_active=True, 
                is_approved=True
            )
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        
        # Validate variant if provided
        variant = None
        if data.get('variant_id'):
            try:
                variant = ProductVariant.objects.get(
                    id=data['variant_id'],
                    product=product,
                    is_active=True
                )
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found")
        
        # Check stock availability
        quantity = data['quantity']
        if variant:
            if variant.stock_quantity < quantity:
                raise serializers.ValidationError(
                    f"Only {variant.stock_quantity} items available in stock"
                )
        else:
            if product.track_inventory and product.stock_quantity < quantity:
                if not product.allow_backorders:
                    raise serializers.ValidationError(
                        f"Only {product.stock_quantity} items available in stock"
                    )
        
        return data


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.ReadOnlyField()
    subtotal = serializers.ReadOnlyField()
    total_weight = serializers.ReadOnlyField()

    class Meta:
        model = Cart
        fields = [
            'id', 'items', 'total_items', 'subtotal', 'total_weight',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class OrderItemSerializer(serializers.ModelSerializer):
    product_title = serializers.ReadOnlyField()
    product_sku = serializers.ReadOnlyField()
    variant_info = serializers.ReadOnlyField()

    class Meta:
        model = OrderItem
        fields = [
            'id', 'product', 'variant', 'product_title', 'product_sku',
            'variant_info', 'quantity', 'unit_price', 'total_price', 'created_at'
        ]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    changed_by_username = serializers.CharField(source='changed_by.username', read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = [
            'id', 'status', 'status_display', 'notes', 'changed_by_username', 'created_at'
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    shipping_address = ShippingAddressSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    total_items = serializers.ReadOnlyField()
    can_be_cancelled = serializers.ReadOnlyField()
    is_paid = serializers.ReadOnlyField()

    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'status', 'status_display', 'payment_status',
            'payment_status_display', 'subtotal', 'tax_amount', 'shipping_cost',
            'discount_amount', 'total_amount', 'shipping_address', 'shipping_method',
            'tracking_number', 'payment_method', 'payment_reference', 'items',
            'status_history', 'total_items', 'can_be_cancelled', 'is_paid',
            'customer_notes', 'created_at', 'updated_at', 'shipped_at', 'delivered_at'
        ]
        read_only_fields = [
            'id', 'order_number', 'created_at', 'updated_at', 'shipped_at', 'delivered_at'
        ]


class OrderCreateSerializer(serializers.Serializer):
    """Serializer for creating orders from cart"""
    shipping_address_id = serializers.UUIDField()
    payment_method = serializers.CharField(max_length=50)
    customer_notes = serializers.CharField(required=False, allow_blank=True)
    coupon_code = serializers.CharField(required=False, allow_blank=True)

    def validate_shipping_address_id(self, value):
        user = self.context['request'].user
        try:
            ShippingAddress.objects.get(id=value, user=user)
        except ShippingAddress.DoesNotExist:
            raise serializers.ValidationError("Invalid shipping address")
        return value

    def validate_coupon_code(self, value):
        if value:
            try:
                coupon = Coupon.objects.get(code=value)
                if not coupon.is_valid:
                    raise serializers.ValidationError("Coupon is not valid")
                return value
            except Coupon.DoesNotExist:
                raise serializers.ValidationError("Invalid coupon code")
        return value


class CouponSerializer(serializers.ModelSerializer):
    discount_type_display = serializers.CharField(source='get_discount_type_display', read_only=True)
    is_valid = serializers.ReadOnlyField()

    class Meta:
        model = Coupon
        fields = [
            'id', 'code', 'name', 'description', 'discount_type', 'discount_type_display',
            'discount_value', 'minimum_amount', 'maximum_discount', 'usage_limit',
            'usage_limit_per_user', 'used_count', 'valid_from', 'valid_until',
            'is_active', 'is_valid'
        ]


class CouponValidationSerializer(serializers.Serializer):
    """Serializer for validating coupon codes"""
    code = serializers.CharField()
    cart_total = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)

    def validate_code(self, value):
        try:
            coupon = Coupon.objects.get(code=value)
            if not coupon.is_valid:
                raise serializers.ValidationError("Coupon is not valid")
            return value
        except Coupon.DoesNotExist:
            raise serializers.ValidationError("Invalid coupon code")


class OrderTrackingSerializer(serializers.Serializer):
    """Serializer for order tracking information"""
    order_number = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    tracking_number = serializers.CharField(read_only=True)
    shipping_method = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    shipped_at = serializers.DateTimeField(read_only=True)
    delivered_at = serializers.DateTimeField(read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Notification, NotificationPreference, PriceAlert, StockAlert

User = get_user_model()


class NotificationSerializer(serializers.ModelSerializer):
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    product_title = serializers.CharField(source='product.title', read_only=True)
    order_number = serializers.CharField(source='order.order_number', read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'notification_type_display', 'title', 'message',
            'product', 'product_title', 'order', 'order_number', 'action_url',
            'is_read', 'is_sent_email', 'is_sent_sms', 'created_at', 'read_at'
        ]
        read_only_fields = [
            'id', 'is_sent_email', 'is_sent_sms', 'created_at', 'read_at'
        ]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            'id', 'email_order_updates', 'email_promotional', 'email_price_alerts',
            'email_stock_alerts', 'email_review_responses', 'email_security_alerts',
            'sms_order_updates', 'sms_security_alerts', 'push_order_updates',
            'push_promotional', 'push_price_alerts', 'push_stock_alerts',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PriceAlertSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    variant_info = serializers.CharField(source='variant.__str__', read_only=True)
    current_price = serializers.ReadOnlyField()

    class Meta:
        model = PriceAlert
        fields = [
            'id', 'product', 'product_title', 'product_slug', 'variant',
            'variant_info', 'target_price', 'current_price', 'is_active',
            'is_triggered', 'created_at', 'triggered_at'
        ]
        read_only_fields = ['id', 'is_triggered', 'created_at', 'triggered_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def validate_target_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Target price must be greater than 0")
        return value

    def validate(self, data):
        from products.models import Product, ProductVariant
        
        # Validate product exists and is available
        try:
            product = Product.objects.get(
                id=data['product'].id if hasattr(data['product'], 'id') else data['product'],
                is_active=True,
                is_approved=True
            )
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        
        # Validate variant if provided
        if data.get('variant'):
            try:
                variant = ProductVariant.objects.get(
                    id=data['variant'].id if hasattr(data['variant'], 'id') else data['variant'],
                    product=product,
                    is_active=True
                )
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found")
        
        return data


class StockAlertSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    variant_info = serializers.CharField(source='variant.__str__', read_only=True)

    class Meta:
        model = StockAlert
        fields = [
            'id', 'product', 'product_title', 'product_slug', 'variant',
            'variant_info', 'is_active', 'is_triggered', 'created_at', 'triggered_at'
        ]
        read_only_fields = ['id', 'is_triggered', 'created_at', 'triggered_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def validate(self, data):
        from products.models import Product, ProductVariant
        
        # Validate product exists and is available
        try:
            product = Product.objects.get(
                id=data['product'].id if hasattr(data['product'], 'id') else data['product'],
                is_active=True,
                is_approved=True
            )
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        
        # Validate variant if provided
        if data.get('variant'):
            try:
                variant = ProductVariant.objects.get(
                    id=data['variant'].id if hasattr(data['variant'], 'id') else data['variant'],
                    product=product,
                    is_active=True
                )
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found")
        
        return data


class CreatePriceAlertSerializer(serializers.Serializer):
    """Serializer for creating price alerts"""
    product_id = serializers.UUIDField()
    variant_id = serializers.UUIDField(required=False, allow_null=True)
    target_price = serializers.DecimalField(max_digits=10, decimal_places=2)

    def validate_target_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Target price must be greater than 0")
        return value

    def validate_product_id(self, value):
        from products.models import Product
        try:
            Product.objects.get(id=value, is_active=True, is_approved=True)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        return value

    def validate(self, data):
        from products.models import Product, ProductVariant
        
        product = Product.objects.get(id=data['product_id'])
        
        # Validate variant if provided
        if data.get('variant_id'):
            try:
                ProductVariant.objects.get(
                    id=data['variant_id'],
                    product=product,
                    is_active=True
                )
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found")
        
        return data


class CreateStockAlertSerializer(serializers.Serializer):
    """Serializer for creating stock alerts"""
    product_id = serializers.UUIDField()
    variant_id = serializers.UUIDField(required=False, allow_null=True)

    def validate_product_id(self, value):
        from products.models import Product
        try:
            Product.objects.get(id=value, is_active=True, is_approved=True)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        return value

    def validate(self, data):
        from products.models import Product, ProductVariant
        
        product = Product.objects.get(id=data['product_id'])
        
        # Validate variant if provided
        if data.get('variant_id'):
            try:
                ProductVariant.objects.get(
                    id=data['variant_id'],
                    product=product,
                    is_active=True
                )
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found")
        
        return data


class NotificationStatsSerializer(serializers.Serializer):
    """Serializer for notification statistics"""
    total_notifications = serializers.IntegerField()
    unread_count = serializers.IntegerField()
    notification_types = serializers.DictField()
    recent_notifications = NotificationSerializer(many=True)

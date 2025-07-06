from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Wishlist, WishlistItem, WishlistShare, ComparisonList, RecentlyViewed
from products.serializers import ProductListSerializer

User = get_user_model()


class WishlistItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.UUIDField(write_only=True)
    variant_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    current_price = serializers.ReadOnlyField()
    is_available = serializers.ReadOnlyField()

    class Meta:
        model = WishlistItem
        fields = [
            'id', 'product', 'product_id', 'variant', 'variant_id',
            'notes', 'current_price', 'is_available', 'added_at'
        ]
        read_only_fields = ['id', 'added_at']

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
        if data.get('variant_id'):
            try:
                variant = ProductVariant.objects.get(
                    id=data['variant_id'],
                    product=product,
                    is_active=True
                )
            except ProductVariant.DoesNotExist:
                raise serializers.ValidationError("Product variant not found")
        
        return data


class WishlistSerializer(serializers.ModelSerializer):
    items = WishlistItemSerializer(many=True, read_only=True)
    total_items = serializers.ReadOnlyField()

    class Meta:
        model = Wishlist
        fields = ['id', 'items', 'total_items', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class WishlistShareSerializer(serializers.ModelSerializer):
    wishlist_user = serializers.CharField(source='wishlist.user.username', read_only=True)
    share_url = serializers.SerializerMethodField()

    class Meta:
        model = WishlistShare
        fields = [
            'id', 'wishlist_user', 'privacy', 'allow_purchases', 
            'share_token', 'share_url', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'share_token', 'created_at', 'updated_at']

    def get_share_url(self, obj):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(f'/wishlist/shared/{obj.share_token}/')
        return f'/wishlist/shared/{obj.share_token}/'

    def create(self, validated_data):
        wishlist, created = Wishlist.objects.get_or_create(
            user=self.context['request'].user
        )
        validated_data['wishlist'] = wishlist
        return super().create(validated_data)


class ComparisonListSerializer(serializers.ModelSerializer):
    products = ProductListSerializer(many=True, read_only=True)
    product_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    product_count = serializers.ReadOnlyField()

    class Meta:
        model = ComparisonList
        fields = [
            'id', 'name', 'products', 'product_ids', 'product_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def create(self, validated_data):
        product_ids = validated_data.pop('product_ids', [])
        validated_data['user'] = self.context['request'].user
        comparison_list = super().create(validated_data)
        
        if product_ids:
            from products.models import Product
            products = Product.objects.filter(
                id__in=product_ids,
                is_active=True,
                is_approved=True
            )
            comparison_list.products.set(products)
        
        return comparison_list

    def update(self, instance, validated_data):
        product_ids = validated_data.pop('product_ids', None)
        instance = super().update(instance, validated_data)
        
        if product_ids is not None:
            from products.models import Product
            products = Product.objects.filter(
                id__in=product_ids,
                is_active=True,
                is_approved=True
            )
            instance.products.set(products)
        
        return instance


class RecentlyViewedSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = RecentlyViewed
        fields = ['id', 'product', 'viewed_at']
        read_only_fields = ['id', 'viewed_at']


class AddToWishlistSerializer(serializers.Serializer):
    """Serializer for adding items to wishlist"""
    product_id = serializers.UUIDField()
    variant_id = serializers.UUIDField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, max_length=500)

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


class AddToComparisonSerializer(serializers.Serializer):
    """Serializer for adding products to comparison"""
    product_id = serializers.UUIDField()

    def validate_product_id(self, value):
        from products.models import Product
        try:
            Product.objects.get(id=value, is_active=True, is_approved=True)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found or not available")
        return value

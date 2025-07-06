from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Category, Brand, Product, ProductImage, ProductAttribute, 
    ProductAttributeValue, ProductVariant
)

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    product_count = serializers.ReadOnlyField()
    full_path = serializers.ReadOnlyField()

    class Meta:
        model = Category
        fields = [
            'id', 'name', 'slug', 'description', 'parent', 'image', 
            'is_active', 'sort_order', 'children', 'product_count', 
            'full_path', 'created_at'
        ]

    def get_children(self, obj):
        if obj.children.exists():
            return CategorySerializer(obj.children.filter(is_active=True), many=True).data
        return []


class BrandSerializer(serializers.ModelSerializer):
    product_count = serializers.ReadOnlyField()

    class Meta:
        model = Brand
        fields = [
            'id', 'name', 'slug', 'logo', 'description', 'website', 
            'is_active', 'product_count', 'created_at'
        ]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_primary', 'sort_order']


class ProductAttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source='attribute.name', read_only=True)

    class Meta:
        model = ProductAttributeValue
        fields = ['id', 'attribute', 'attribute_name', 'value', 'slug', 'color_code', 'sort_order']


class ProductVariantSerializer(serializers.ModelSerializer):
    attribute_values = ProductAttributeValueSerializer(many=True, read_only=True)
    effective_price = serializers.ReadOnlyField()
    is_in_stock = serializers.ReadOnlyField()

    class Meta:
        model = ProductVariant
        fields = [
            'id', 'sku', 'price', 'compare_price', 'stock_quantity', 
            'weight', 'attribute_values', 'effective_price', 'is_in_stock',
            'is_active', 'created_at'
        ]


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for product lists"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    brand_name = serializers.CharField(source='brand.name', read_only=True)
    seller_name = serializers.CharField(source='seller.username', read_only=True)
    primary_image = serializers.SerializerMethodField()
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()
    is_in_stock = serializers.ReadOnlyField()

    class Meta:
        model = Product
        fields = [
            'id', 'title', 'slug', 'short_description', 'category_name', 
            'brand_name', 'seller_name', 'price', 'compare_price', 
            'primary_image', 'average_rating', 'review_count', 
            'discount_percentage', 'is_in_stock', 'is_featured', 
            'condition', 'created_at'
        ]

    def get_primary_image(self, obj):
        primary_image = obj.images.filter(is_primary=True).first()
        if primary_image:
            return ProductImageSerializer(primary_image).data
        elif obj.images.exists():
            return ProductImageSerializer(obj.images.first()).data
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single product view"""
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    seller_name = serializers.CharField(source='seller.username', read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()
    is_in_stock = serializers.ReadOnlyField()
    is_low_stock = serializers.ReadOnlyField()

    class Meta:
        model = Product
        fields = [
            'id', 'title', 'slug', 'description', 'short_description',
            'category', 'brand', 'seller_name', 'price', 'compare_price',
            'sku', 'stock_quantity', 'track_inventory', 'allow_backorders',
            'weight', 'dimensions_length', 'dimensions_width', 'dimensions_height',
            'condition', 'is_digital', 'requires_shipping', 'is_featured',
            'meta_title', 'meta_description', 'tags', 'images', 'variants',
            'average_rating', 'review_count', 'discount_percentage',
            'is_in_stock', 'is_low_stock', 'created_at', 'updated_at'
        ]


class ProductCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating products"""
    
    class Meta:
        model = Product
        fields = [
            'title', 'description', 'short_description', 'category', 'brand',
            'price', 'compare_price', 'cost_price', 'stock_quantity',
            'low_stock_threshold', 'track_inventory', 'allow_backorders',
            'weight', 'dimensions_length', 'dimensions_width', 'dimensions_height',
            'condition', 'is_digital', 'requires_shipping', 'meta_title',
            'meta_description', 'tags'
        ]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0")
        return value

    def validate_compare_price(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Compare price must be greater than 0")
        return value

    def validate(self, data):
        if data.get('compare_price') and data.get('price'):
            if data['compare_price'] <= data['price']:
                raise serializers.ValidationError(
                    "Compare price must be greater than regular price"
                )
        return data

    def create(self, validated_data):
        # Set seller to current user
        validated_data['seller'] = self.context['request'].user
        return super().create(validated_data)


class ProductAttributeSerializer(serializers.ModelSerializer):
    values = ProductAttributeValueSerializer(many=True, read_only=True)

    class Meta:
        model = ProductAttribute
        fields = ['id', 'name', 'slug', 'is_required', 'is_variation', 'sort_order', 'values']


class ProductSearchSerializer(serializers.Serializer):
    """Serializer for product search parameters"""
    q = serializers.CharField(required=False, help_text="Search query")
    category = serializers.UUIDField(required=False, help_text="Category ID")
    brand = serializers.UUIDField(required=False, help_text="Brand ID")
    min_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    max_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    condition = serializers.ChoiceField(choices=Product.CONDITION_CHOICES, required=False)
    in_stock = serializers.BooleanField(required=False, default=True)
    featured = serializers.BooleanField(required=False)
    rating = serializers.IntegerField(min_value=1, max_value=5, required=False)
    sort_by = serializers.ChoiceField(
        choices=[
            'created_at', '-created_at', 'price', '-price', 
            'title', '-title', 'average_rating', '-average_rating'
        ],
        required=False,
        default='-created_at'
    )


class ProductFilterSerializer(serializers.Serializer):
    """Serializer for product filter options"""
    categories = CategorySerializer(many=True, read_only=True)
    brands = BrandSerializer(many=True, read_only=True)
    price_range = serializers.SerializerMethodField()
    conditions = serializers.SerializerMethodField()
    attributes = ProductAttributeSerializer(many=True, read_only=True)

    def get_price_range(self, obj):
        return {
            'min': obj.get('min_price', 0),
            'max': obj.get('max_price', 0)
        }

    def get_conditions(self, obj):
        return [{'value': choice[0], 'label': choice[1]} for choice in Product.CONDITION_CHOICES]

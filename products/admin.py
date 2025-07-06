from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    Category, Brand, Product, ProductImage, ProductAttribute, 
    ProductAttributeValue, ProductVariant
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'sort_order', 'product_count', 'created_at']
    list_filter = ['is_active', 'parent', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'sort_order']
    ordering = ['sort_order', 'name']

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'product_count', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active']

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'is_primary', 'sort_order']
    readonly_fields = ['image_preview']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = ['sku', 'price', 'stock_quantity', 'is_active']
    readonly_fields = ['sku']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'category', 'brand', 'seller', 'price', 'stock_status', 
        'is_featured', 'is_approved', 'average_rating', 'created_at'
    ]
    list_filter = [
        'category', 'brand', 'condition', 'is_active', 'is_approved', 
        'is_featured', 'is_bestseller', 'created_at'
    ]
    search_fields = ['title', 'description', 'sku', 'tags']
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ['is_featured', 'is_approved']
    readonly_fields = ['sku', 'average_rating', 'review_count', 'created_at', 'updated_at']
    inlines = [ProductImageInline, ProductVariantInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'description', 'short_description', 'category', 'brand', 'seller')
        }),
        ('Pricing', {
            'fields': ('price', 'compare_price', 'cost_price')
        }),
        ('Inventory', {
            'fields': ('sku', 'stock_quantity', 'low_stock_threshold', 'track_inventory', 'allow_backorders')
        }),
        ('Physical Attributes', {
            'fields': ('weight', 'dimensions_length', 'dimensions_width', 'dimensions_height'),
            'classes': ('collapse',)
        }),
        ('Product Features', {
            'fields': ('condition', 'is_digital', 'requires_shipping', 'is_featured', 'is_bestseller')
        }),
        ('SEO & Metadata', {
            'fields': ('meta_title', 'meta_description', 'tags'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active', 'is_approved', 'published_at')
        }),
        ('Statistics', {
            'fields': ('average_rating', 'review_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    actions = ['approve_products', 'disapprove_products', 'mark_as_featured', 'unmark_as_featured']

    def stock_status(self, obj):
        if not obj.track_inventory:
            return format_html('<span style="color: blue;">Not Tracked</span>')
        elif obj.stock_quantity == 0:
            return format_html('<span style="color: red;">Out of Stock</span>')
        elif obj.is_low_stock:
            return format_html('<span style="color: orange;">Low Stock ({})</span>', obj.stock_quantity)
        else:
            return format_html('<span style="color: green;">In Stock ({})</span>', obj.stock_quantity)
    stock_status.short_description = 'Stock Status'

    def approve_products(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'{updated} products approved successfully.')
    approve_products.short_description = 'Approve selected products'

    def disapprove_products(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f'{updated} products disapproved.')
    disapprove_products.short_description = 'Disapprove selected products'

    def mark_as_featured(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f'{updated} products marked as featured.')
    mark_as_featured.short_description = 'Mark as featured'

    def unmark_as_featured(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f'{updated} products unmarked as featured.')
    unmark_as_featured.short_description = 'Unmark as featured'


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'image_preview', 'alt_text', 'is_primary', 'sort_order', 'created_at']
    list_filter = ['is_primary', 'created_at']
    search_fields = ['product__title', 'alt_text']
    list_editable = ['is_primary', 'sort_order']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'


class ProductAttributeValueInline(admin.TabularInline):
    model = ProductAttributeValue
    extra = 1
    fields = ['value', 'slug', 'color_code', 'sort_order']
    prepopulated_fields = {'slug': ('value',)}


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_required', 'is_variation', 'sort_order', 'value_count']
    list_filter = ['is_required', 'is_variation']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_required', 'is_variation', 'sort_order']
    inlines = [ProductAttributeValueInline]

    def value_count(self, obj):
        return obj.values.count()
    value_count.short_description = 'Values'


@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = ['attribute', 'value', 'color_preview', 'sort_order']
    list_filter = ['attribute']
    search_fields = ['attribute__name', 'value']
    prepopulated_fields = {'slug': ('value',)}
    list_editable = ['sort_order']

    def color_preview(self, obj):
        if obj.color_code:
            return format_html(
                '<div style="width: 20px; height: 20px; background-color: {}; border: 1px solid #ccc;"></div>',
                obj.color_code
            )
        return "No color"
    color_preview.short_description = 'Color'


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['product', 'variant_info', 'sku', 'effective_price', 'stock_quantity', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'product__category']
    search_fields = ['product__title', 'sku']
    readonly_fields = ['sku', 'effective_price']
    filter_horizontal = ['attribute_values']

    def variant_info(self, obj):
        attrs = ", ".join([str(av) for av in obj.attribute_values.all()])
        return attrs or "No attributes"
    variant_info.short_description = 'Variant'

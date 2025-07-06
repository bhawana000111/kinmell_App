import django_filters
from django.db.models import Q, F
from .models import Product, Category, Brand


class ProductFilter(django_filters.FilterSet):
    """Advanced product filtering"""
    
    # Price range
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    
    # Category filtering (including subcategories)
    category = django_filters.ModelChoiceFilter(
        queryset=Category.objects.filter(is_active=True),
        method='filter_by_category'
    )
    
    # Brand filtering
    brand = django_filters.ModelChoiceFilter(
        queryset=Brand.objects.filter(is_active=True)
    )
    
    # Condition filtering
    condition = django_filters.ChoiceFilter(choices=Product.CONDITION_CHOICES)
    
    # Stock status
    in_stock = django_filters.BooleanFilter(method='filter_in_stock')
    
    # Featured products
    featured = django_filters.BooleanFilter(field_name='is_featured')
    
    # Bestsellers
    bestseller = django_filters.BooleanFilter(field_name='is_bestseller')
    
    # Rating filter (minimum rating)
    min_rating = django_filters.NumberFilter(method='filter_min_rating')
    
    # Seller filter
    seller = django_filters.CharFilter(field_name='seller__username', lookup_expr='icontains')
    
    # Free shipping (digital products or specific conditions)
    free_shipping = django_filters.BooleanFilter(method='filter_free_shipping')
    
    # Discount filter
    on_sale = django_filters.BooleanFilter(method='filter_on_sale')

    class Meta:
        model = Product
        fields = [
            'min_price', 'max_price', 'category', 'brand', 'condition',
            'in_stock', 'featured', 'bestseller', 'min_rating', 'seller',
            'free_shipping', 'on_sale'
        ]

    def filter_by_category(self, queryset, name, value):
        """Filter by category including all subcategories"""
        if value:
            # Get all subcategories
            def get_all_subcategories(category):
                subcategories = [category]
                for child in category.children.filter(is_active=True):
                    subcategories.extend(get_all_subcategories(child))
                return subcategories
            
            all_categories = get_all_subcategories(value)
            return queryset.filter(category__in=all_categories)
        return queryset

    def filter_in_stock(self, queryset, name, value):
        """Filter products that are in stock"""
        if value:
            return queryset.filter(
                Q(track_inventory=False) |
                Q(stock_quantity__gt=0) |
                Q(allow_backorders=True)
            )
        return queryset

    def filter_min_rating(self, queryset, name, value):
        """Filter products with minimum average rating"""
        if value:
            from django.db.models import Avg
            return queryset.annotate(
                avg_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True))
            ).filter(avg_rating__gte=value)
        return queryset

    def filter_free_shipping(self, queryset, name, value):
        """Filter products with free shipping"""
        if value:
            return queryset.filter(
                Q(is_digital=True) | Q(requires_shipping=False)
            )
        return queryset

    def filter_on_sale(self, queryset, name, value):
        """Filter products that are on sale (have compare price)"""
        if value:
            return queryset.filter(
                compare_price__isnull=False,
                compare_price__gt=F('price')
            )
        return queryset


class CategoryFilter(django_filters.FilterSet):
    """Filter categories"""
    parent = django_filters.ModelChoiceFilter(
        queryset=Category.objects.filter(is_active=True)
    )
    
    class Meta:
        model = Category
        fields = ['parent', 'is_active']


class BrandFilter(django_filters.FilterSet):
    """Filter brands"""
    name = django_filters.CharFilter(lookup_expr='icontains')
    
    class Meta:
        model = Brand
        fields = ['name', 'is_active']

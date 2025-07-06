from rest_framework import generics, filters, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.exceptions import PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Min, Max, Avg, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import (
    Category, Brand, Product, ProductImage, ProductAttribute, 
    ProductAttributeValue, ProductVariant
)
from .serializers import (
    CategorySerializer, BrandSerializer, ProductListSerializer, 
    ProductDetailSerializer, ProductCreateUpdateSerializer,
    ProductAttributeSerializer, ProductSearchSerializer, ProductFilterSerializer
)
from .filters import ProductFilter


class CategoryListView(generics.ListAPIView):
    """List all active categories"""
    queryset = Category.objects.filter(is_active=True, parent=None).order_by('sort_order', 'name')
    serializer_class = CategorySerializer
    permission_classes = []  # Public endpoint


class CategoryDetailView(generics.RetrieveAPIView):
    """Get category details"""
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    lookup_field = 'slug'


class BrandListView(generics.ListAPIView):
    """List all active brands"""
    queryset = Brand.objects.filter(is_active=True).order_by('name')
    serializer_class = BrandSerializer


class ProductListView(generics.ListAPIView):
    """List products with filtering and search"""
    serializer_class = ProductListSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ['title', 'description', 'tags', 'brand__name', 'category__name']
    ordering_fields = ['created_at', 'price', 'title', 'average_rating']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = Product.objects.filter(
            is_active=True, 
            is_approved=True
        ).select_related('category', 'brand', 'seller').prefetch_related('images')
        
        # Add annotations for sorting
        queryset = queryset.annotate(
            average_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True))
        )
        
        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    """Get product details"""
    queryset = Product.objects.filter(is_active=True, is_approved=True)
    serializer_class = ProductDetailSerializer
    lookup_field = 'slug'

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Track recently viewed (if user is authenticated)
        if request.user.is_authenticated:
            from wishlist.models import RecentlyViewed
            RecentlyViewed.objects.update_or_create(
                user=request.user,
                product=instance,
                defaults={'viewed_at': timezone.now()}
            )
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class ProductCreateView(generics.CreateAPIView):
    """Create a new product (traders only)"""
    serializer_class = ProductCreateUpdateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # Only traders can create products
        if self.request.user.role != 'trader':
            raise PermissionDenied("Only traders can create products")
        
        # Check if trader is verified
        if not self.request.user.is_verified:
            raise PermissionDenied("Your trader account must be verified to create products")
        
        serializer.save(seller=self.request.user)


class ProductUpdateView(generics.UpdateAPIView):
    """Update product (owner only)"""
    serializer_class = ProductCreateUpdateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Product.objects.filter(seller=self.request.user)


class ProductDeleteView(generics.DestroyAPIView):
    """Delete product (owner only)"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Product.objects.filter(seller=self.request.user)


class MyProductsView(generics.ListAPIView):
    """List current user's products"""
    serializer_class = ProductListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'price', 'title', 'is_approved']
    ordering = ['-created_at']

    def get_queryset(self):
        return Product.objects.filter(
            seller=self.request.user
        ).select_related('category', 'brand').prefetch_related('images')


class FeaturedProductsView(generics.ListAPIView):
    """List featured products"""
    serializer_class = ProductListSerializer
    
    def get_queryset(self):
        return Product.objects.filter(
            is_active=True, 
            is_approved=True, 
            is_featured=True
        ).select_related('category', 'brand', 'seller').prefetch_related('images')[:20]


class BestSellersView(generics.ListAPIView):
    """List bestselling products"""
    serializer_class = ProductListSerializer
    
    def get_queryset(self):
        return Product.objects.filter(
            is_active=True, 
            is_approved=True, 
            is_bestseller=True
        ).select_related('category', 'brand', 'seller').prefetch_related('images')[:20]


class NewArrivalsView(generics.ListAPIView):
    """List new arrivals"""
    serializer_class = ProductListSerializer
    
    def get_queryset(self):
        return Product.objects.filter(
            is_active=True, 
            is_approved=True
        ).select_related('category', 'brand', 'seller').prefetch_related('images').order_by('-created_at')[:20]


@api_view(['GET'])
def product_filters(request):
    """Get available filter options for products"""
    # Get active categories
    categories = Category.objects.filter(is_active=True).order_by('sort_order', 'name')
    
    # Get active brands
    brands = Brand.objects.filter(is_active=True).order_by('name')
    
    # Get price range
    price_range = Product.objects.filter(
        is_active=True, is_approved=True
    ).aggregate(
        min_price=Min('price'),
        max_price=Max('price')
    )
    
    # Get attributes used for variations
    attributes = ProductAttribute.objects.filter(
        is_variation=True
    ).prefetch_related('values').order_by('sort_order', 'name')
    
    data = {
        'categories': CategorySerializer(categories, many=True).data,
        'brands': BrandSerializer(brands, many=True).data,
        'price_range': price_range,
        'conditions': [{'value': choice[0], 'label': choice[1]} for choice in Product.CONDITION_CHOICES],
        'attributes': ProductAttributeSerializer(attributes, many=True).data
    }
    
    return Response(data)


@api_view(['GET'])
def product_search_suggestions(request):
    """Get search suggestions"""
    query = request.GET.get('q', '').strip()
    
    if not query or len(query) < 2:
        return Response({'suggestions': []})
    
    # Get product suggestions
    products = Product.objects.filter(
        Q(title__icontains=query) | Q(tags__icontains=query),
        is_active=True,
        is_approved=True
    ).values('title', 'slug')[:5]
    
    # Get category suggestions
    categories = Category.objects.filter(
        name__icontains=query,
        is_active=True
    ).values('name', 'slug')[:3]
    
    # Get brand suggestions
    brands = Brand.objects.filter(
        name__icontains=query,
        is_active=True
    ).values('name', 'slug')[:3]
    
    suggestions = {
        'products': list(products),
        'categories': list(categories),
        'brands': list(brands)
    }
    
    return Response({'suggestions': suggestions})


@api_view(['GET'])
def related_products(request, product_id):
    """Get related products"""
    try:
        product = Product.objects.get(id=product_id, is_active=True, is_approved=True)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=404)
    
    # Get related products from same category
    related = Product.objects.filter(
        category=product.category,
        is_active=True,
        is_approved=True
    ).exclude(id=product.id).select_related('category', 'brand', 'seller').prefetch_related('images')[:8]
    
    serializer = ProductListSerializer(related, many=True)
    return Response({'related_products': serializer.data})


class ProductAttributeListView(generics.ListAPIView):
    """List product attributes"""
    queryset = ProductAttribute.objects.all().order_by('sort_order', 'name')
    serializer_class = ProductAttributeSerializer

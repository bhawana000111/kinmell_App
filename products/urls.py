from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'products'

urlpatterns = [
    # Categories
    path('categories/', views.CategoryListView.as_view(), name='category-list'),
    path('categories/<slug:slug>/', views.CategoryDetailView.as_view(), name='category-detail'),
    
    # Brands
    path('brands/', views.BrandListView.as_view(), name='brand-list'),
    
    # Products
    path('', views.ProductListView.as_view(), name='product-list'),
    path('create/', views.ProductCreateView.as_view(), name='product-create'),
    path('my-products/', views.MyProductsView.as_view(), name='my-products'),
    path('featured/', views.FeaturedProductsView.as_view(), name='featured-products'),
    path('bestsellers/', views.BestSellersView.as_view(), name='bestsellers'),
    path('new-arrivals/', views.NewArrivalsView.as_view(), name='new-arrivals'),
    
    # Product details and management
    path('<slug:slug>/', views.ProductDetailView.as_view(), name='product-detail'),
    path('<uuid:pk>/update/', views.ProductUpdateView.as_view(), name='product-update'),
    path('<uuid:pk>/delete/', views.ProductDeleteView.as_view(), name='product-delete'),
    
    # Utility endpoints
    path('filters/options/', views.product_filters, name='product-filters'),
    path('search/suggestions/', views.product_search_suggestions, name='search-suggestions'),
    path('<uuid:product_id>/related/', views.related_products, name='related-products'),
    
    # Attributes
    path('attributes/', views.ProductAttributeListView.as_view(), name='attribute-list'),
]

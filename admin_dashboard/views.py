from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Sum, Avg, F
from django.utils import timezone
from datetime import timedelta, datetime
from django.db.models.functions import TruncDate, TruncMonth
from accounts.models import TraderProfile
from products.models import Product, Category, Brand
from orders.models import Order, OrderItem
from reviews.models import Review
from notifications.models import Notification
from accounts.serializers import UserProfileSerializer, TraderProfileSerializer
from products.serializers import ProductListSerializer, CategorySerializer, BrandSerializer
from orders.serializers import OrderSerializer
from reviews.serializers import ReviewSerializer

User = get_user_model()


class IsAdminUser(permissions.BasePermission):
    """
    Custom permission to only allow admin users.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'admin'


class AdminDashboardView(APIView):
    """
    Comprehensive admin dashboard with key metrics and insights
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        # Get date ranges
        today = timezone.now().date()
        last_30_days = today - timedelta(days=30)
        last_7_days = today - timedelta(days=7)
        last_year = today - timedelta(days=365)
        
        # User statistics
        total_users = User.objects.count()
        new_users_30_days = User.objects.filter(date_joined__gte=last_30_days).count()
        active_customers = User.objects.filter(role='customer', is_active=True).count()
        active_traders = User.objects.filter(role='trader', is_active=True).count()
        
        # Trader statistics
        pending_traders = TraderProfile.objects.filter(verification_status='pending').count()
        approved_traders = TraderProfile.objects.filter(verification_status='approved').count()
        rejected_traders = TraderProfile.objects.filter(verification_status='rejected').count()
        
        # Product statistics
        total_products = Product.objects.count()
        active_products = Product.objects.filter(is_active=True).count()
        featured_products = Product.objects.filter(is_featured=True).count()
        pending_approval = Product.objects.filter(is_approved=False).count()
        low_stock_products = Product.objects.filter(
            stock_quantity__lte=F('low_stock_threshold'),
            track_inventory=True
        ).count()
        
        # Order statistics
        total_orders = Order.objects.count()
        orders_30_days = Order.objects.filter(created_at__gte=last_30_days).count()
        orders_7_days = Order.objects.filter(created_at__gte=last_7_days).count()
        pending_orders = Order.objects.filter(status__in=['pending', 'processing']).count()
        
        # Revenue statistics
        total_revenue = Order.objects.filter(status='delivered').aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        
        revenue_30_days = Order.objects.filter(
            status='delivered',
            created_at__gte=last_30_days
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        
        revenue_7_days = Order.objects.filter(
            status='delivered',
            created_at__gte=last_7_days
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        
        # Review statistics
        total_reviews = Review.objects.count()
        average_rating = Review.objects.aggregate(avg=Avg('rating'))['avg'] or 0
        reviews_30_days = Review.objects.filter(created_at__gte=last_30_days).count()
        
        # Top performing products
        top_products = Product.objects.annotate(
            order_count=Count('orderitem'),
            revenue=Sum(F('orderitem__quantity') * F('orderitem__price'))
        ).filter(revenue__isnull=False).order_by('-revenue')[:10]
        
        # Top categories by revenue
        top_categories = Category.objects.annotate(
            revenue=Sum(F('products__orderitem__quantity') * F('products__orderitem__price'))
        ).filter(revenue__isnull=False).order_by('-revenue')[:5]
        
        # Recent orders
        recent_orders = Order.objects.order_by('-created_at')[:10]
        
        # Recent reviews
        recent_reviews = Review.objects.order_by('-created_at')[:10]
        
        # Daily sales for the last 30 days
        daily_sales = Order.objects.filter(
            created_at__gte=last_30_days,
            status='delivered'
        ).annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(
            revenue=Sum('total_amount'),
            orders=Count('id')
        ).order_by('date')
        
        dashboard_data = {
            'statistics': {
                'users': {
                    'total': total_users,
                    'new_30_days': new_users_30_days,
                    'active_customers': active_customers,
                    'active_traders': active_traders,
                },
                'traders': {
                    'pending': pending_traders,
                    'approved': approved_traders,
                    'rejected': rejected_traders,
                },
                'products': {
                    'total': total_products,
                    'active': active_products,
                    'featured': featured_products,
                    'pending_approval': pending_approval,
                    'low_stock': low_stock_products,
                },
                'orders': {
                    'total': total_orders,
                    'last_30_days': orders_30_days,
                    'last_7_days': orders_7_days,
                    'pending': pending_orders,
                },
                'revenue': {
                    'total': float(total_revenue),
                    'last_30_days': float(revenue_30_days),
                    'last_7_days': float(revenue_7_days),
                },
                'reviews': {
                    'total': total_reviews,
                    'average_rating': round(float(average_rating), 2),
                    'last_30_days': reviews_30_days,
                }
            },
            'top_products': ProductListSerializer(top_products, many=True, context={'request': request}).data,
            'top_categories': CategorySerializer(top_categories, many=True).data,
            'recent_orders': OrderSerializer(recent_orders, many=True, context={'request': request}).data,
            'recent_reviews': ReviewSerializer(recent_reviews, many=True, context={'request': request}).data,
            'daily_sales': list(daily_sales),
        }
        
        return Response(dashboard_data)


class AdminUserManagementView(generics.ListAPIView):
    """
    Admin user management with filtering and search
    """
    serializer_class = UserProfileSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        queryset = User.objects.all()
        
        # Filter by role
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Search by name or email
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(username__icontains=search)
            )
        
        return queryset.order_by('-date_joined')


class AdminProductManagementView(generics.ListAPIView):
    """
    Admin product management with filtering and search
    """
    serializer_class = ProductListSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        queryset = Product.objects.all()
        
        # Filter by approval status
        is_approved = self.request.query_params.get('is_approved')
        if is_approved is not None:
            queryset = queryset.filter(is_approved=is_approved.lower() == 'true')
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category_id=category)
        
        # Filter by seller
        seller = self.request.query_params.get('seller')
        if seller:
            queryset = queryset.filter(seller_id=seller)
        
        # Search by title or SKU
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(sku__icontains=search) |
                Q(description__icontains=search)
            )
        
        return queryset.order_by('-created_at')


@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_analytics(request):
    """
    Advanced analytics for admin dashboard
    """
    # Get date range from query params
    days = int(request.GET.get('days', 30))
    start_date = timezone.now().date() - timedelta(days=days)
    
    # Sales analytics
    sales_data = Order.objects.filter(
        created_at__gte=start_date,
        status='delivered'
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        revenue=Sum('total_amount'),
        orders=Count('id'),
        avg_order_value=Avg('total_amount')
    ).order_by('date')
    
    # Category performance
    category_performance = OrderItem.objects.filter(
        order__created_at__gte=start_date,
        order__status='delivered'
    ).values(
        'product__category__name'
    ).annotate(
        revenue=Sum(F('quantity') * F('price')),
        items_sold=Sum('quantity'),
        orders=Count('order', distinct=True)
    ).order_by('-revenue')
    
    # Seller performance
    seller_performance = OrderItem.objects.filter(
        order__created_at__gte=start_date,
        order__status='delivered'
    ).values(
        'product__seller__first_name',
        'product__seller__last_name',
        'product__seller__id'
    ).annotate(
        revenue=Sum(F('quantity') * F('price')),
        items_sold=Sum('quantity'),
        orders=Count('order', distinct=True)
    ).order_by('-revenue')[:10]
    
    # User growth
    user_growth = User.objects.filter(
        date_joined__gte=start_date
    ).annotate(
        date=TruncDate('date_joined')
    ).values('date').annotate(
        new_users=Count('id')
    ).order_by('date')
    
    return Response({
        'period': f'Last {days} days',
        'sales_data': list(sales_data),
        'category_performance': list(category_performance),
        'seller_performance': list(seller_performance),
        'user_growth': list(user_growth),
        'summary': {
            'total_revenue': float(Order.objects.filter(
                created_at__gte=start_date,
                status='delivered'
            ).aggregate(total=Sum('total_amount'))['total'] or 0),
            'total_orders': Order.objects.filter(
                created_at__gte=start_date
            ).count(),
            'new_users': User.objects.filter(
                date_joined__gte=start_date
            ).count(),
        }
    })


@api_view(['POST'])
@permission_classes([IsAdminUser])
def bulk_approve_products(request):
    """
    Bulk approve products
    """
    product_ids = request.data.get('product_ids', [])
    
    if not product_ids:
        return Response(
            {'error': 'product_ids are required'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    updated_count = Product.objects.filter(
        id__in=product_ids
    ).update(is_approved=True)
    
    return Response({
        'message': f'Successfully approved {updated_count} products'
    })


@api_view(['POST'])
@permission_classes([IsAdminUser])
def toggle_user_status(request, user_id):
    """
    Toggle user active status
    """
    try:
        user = User.objects.get(id=user_id)
        user.is_active = not user.is_active
        user.save()
        
        return Response({
            'message': f'User {"activated" if user.is_active else "deactivated"} successfully',
            'user': UserProfileSerializer(user).data
        })
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )

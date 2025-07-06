from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Sum, Avg, F
from datetime import timedelta
from accounts.models import TraderProfile
from accounts.serializers import TraderProfileSerializer
from products.models import Product, Category, Brand
from orders.models import Order, OrderItem
from reviews.models import Review
from products.serializers import ProductListSerializer, ProductDetailSerializer
from orders.serializers import OrderSerializer
import secrets
import string

User = get_user_model()


class IsAdminUser(permissions.BasePermission):
    """
    Custom permission to only allow admin users.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'admin'


class PendingTradersView(generics.ListAPIView):
    """
    List all pending trader registrations (Admin only)
    """
    serializer_class = TraderProfileSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        return TraderProfile.objects.filter(verification_status='pending').order_by('-created_at')


class TraderListView(generics.ListAPIView):
    """
    List all traders with their verification status (Admin only)
    """
    serializer_class = TraderProfileSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        return TraderProfile.objects.all().order_by('-created_at')


class ApproveTraderView(APIView):
    """
    Approve a trader and send credentials via email (Admin only)
    """
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            trader_profile = TraderProfile.objects.get(pk=pk)
        except TraderProfile.DoesNotExist:
            return Response({
                'error': 'Trader profile not found'
            }, status=status.HTTP_404_NOT_FOUND)

        if trader_profile.verification_status == 'approved':
            return Response({
                'message': 'Trader is already approved'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Generate a secure password
        password = self.generate_password()

        # Update trader profile
        trader_profile.verification_status = 'approved'
        trader_profile.verified_by = request.user
        trader_profile.verified_at = timezone.now()
        trader_profile.verification_notes = request.data.get('notes', '')
        trader_profile.save()

        # Update user verification status
        trader_profile.user.is_verified = True
        trader_profile.user.set_password(password)
        trader_profile.user.save()

        # Send credentials via email
        self.send_approval_email(trader_profile, password)

        return Response({
            'message': 'Trader approved successfully and credentials sent via email',
            'trader_profile': TraderProfileSerializer(trader_profile).data
        }, status=status.HTTP_200_OK)

    def generate_password(self, length=12):
        """Generate a secure random password"""
        characters = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(characters) for _ in range(length))
        return password

    def send_approval_email(self, trader_profile, password):
        """Send approval email with credentials"""
        subject = 'Your Kinmel Ecommerce Trader Account Has Been Approved!'

        message = f"""
        Dear {trader_profile.user.get_full_name() or trader_profile.user.username},

        Congratulations! Your trader account for {trader_profile.company_name} has been approved.

        Your login credentials:
        Username: {trader_profile.user.username}
        Password: {password}

        Please log in to your account and change your password immediately for security.

        You can now:
        - Access your trader dashboard
        - Upload and manage products
        - Process orders
        - Update your company profile

        If you have any questions, please contact our support team.

        Welcome to Kinmel Ecommerce!

        Best regards,
        Kinmel Ecommerce Team
        """

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [trader_profile.user.email],
                fail_silently=False,
            )
        except Exception as e:
            # Log the error but don't fail the approval process
            print(f"Failed to send approval email: {e}")


class RejectTraderView(APIView):
    """
    Reject a trader registration (Admin only)
    """
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            trader_profile = TraderProfile.objects.get(pk=pk)
        except TraderProfile.DoesNotExist:
            return Response({
                'error': 'Trader profile not found'
            }, status=status.HTTP_404_NOT_FOUND)

        if trader_profile.verification_status == 'rejected':
            return Response({
                'message': 'Trader is already rejected'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Update trader profile
        trader_profile.verification_status = 'rejected'
        trader_profile.verified_by = request.user
        trader_profile.verified_at = timezone.now()
        trader_profile.verification_notes = request.data.get('notes', 'Application rejected')
        trader_profile.save()

        # Update user verification status
        trader_profile.user.is_verified = False
        trader_profile.user.save()

        # Send rejection email
        self.send_rejection_email(trader_profile)

        return Response({
            'message': 'Trader registration rejected',
            'trader_profile': TraderProfileSerializer(trader_profile).data
        }, status=status.HTTP_200_OK)

    def send_rejection_email(self, trader_profile):
        """Send rejection email"""
        subject = 'Kinmel Ecommerce Trader Application Update'

        message = f"""
        Dear {trader_profile.user.get_full_name() or trader_profile.user.username},

        Thank you for your interest in becoming a trader on Kinmel Ecommerce.

        After reviewing your application for {trader_profile.company_name}, we regret to inform you that we cannot approve your trader account at this time.

        Reason: {trader_profile.verification_notes}

        You may resubmit your application with updated information if you believe this decision was made in error.

        If you have any questions, please contact our support team.

        Thank you for your understanding.

        Best regards,
        Kinmel Ecommerce Team
        """

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [trader_profile.user.email],
                fail_silently=False,
            )
        except Exception as e:
            # Log the error but don't fail the rejection process
            print(f"Failed to send rejection email: {e}")


class TraderDashboardView(APIView):
    """
    Trader dashboard with comprehensive statistics and insights
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'trader':
            return Response(
                {'error': 'Access denied. Trader role required.'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            trader_profile = TraderProfile.objects.get(user=request.user)
        except TraderProfile.DoesNotExist:
            return Response(
                {'error': 'Trader profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get date ranges
        today = timezone.now().date()
        last_30_days = today - timedelta(days=30)
        last_7_days = today - timedelta(days=7)

        # Product statistics
        products = Product.objects.filter(seller=request.user)
        total_products = products.count()
        active_products = products.filter(is_active=True).count()
        featured_products = products.filter(is_featured=True).count()
        low_stock_products = products.filter(
            stock_quantity__lte=F('low_stock_threshold'),
            track_inventory=True
        ).count()

        # Order statistics
        orders = Order.objects.filter(items__product__seller=request.user).distinct()
        total_orders = orders.count()
        orders_last_30_days = orders.filter(created_at__gte=last_30_days).count()
        orders_last_7_days = orders.filter(created_at__gte=last_7_days).count()

        # Revenue statistics
        order_items = OrderItem.objects.filter(product__seller=request.user)
        total_revenue = order_items.aggregate(
            total=Sum(F('quantity') * F('price'))
        )['total'] or 0

        revenue_last_30_days = order_items.filter(
            order__created_at__gte=last_30_days
        ).aggregate(
            total=Sum(F('quantity') * F('price'))
        )['total'] or 0

        revenue_last_7_days = order_items.filter(
            order__created_at__gte=last_7_days
        ).aggregate(
            total=Sum(F('quantity') * F('price'))
        )['total'] or 0

        # Review statistics
        reviews = Review.objects.filter(product__seller=request.user)
        total_reviews = reviews.count()
        average_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating'] or 0

        # Top performing products
        top_products = products.annotate(
            order_count=Count('orderitem'),
            revenue=Sum(F('orderitem__quantity') * F('orderitem__price'))
        ).order_by('-revenue')[:5]

        # Recent orders
        recent_orders = orders.order_by('-created_at')[:10]

        dashboard_data = {
            'trader_profile': TraderProfileSerializer(trader_profile).data,
            'statistics': {
                'products': {
                    'total': total_products,
                    'active': active_products,
                    'featured': featured_products,
                    'low_stock': low_stock_products,
                },
                'orders': {
                    'total': total_orders,
                    'last_30_days': orders_last_30_days,
                    'last_7_days': orders_last_7_days,
                },
                'revenue': {
                    'total': float(total_revenue),
                    'last_30_days': float(revenue_last_30_days),
                    'last_7_days': float(revenue_last_7_days),
                },
                'reviews': {
                    'total': total_reviews,
                    'average_rating': round(float(average_rating), 2),
                }
            },
            'top_products': ProductListSerializer(top_products, many=True, context={'request': request}).data,
            'recent_orders': OrderSerializer(recent_orders, many=True, context={'request': request}).data,
        }

        return Response(dashboard_data)


class TraderProductListView(generics.ListCreateAPIView):
    """
    List and create products for authenticated traders
    """
    serializer_class = ProductListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role != 'trader':
            return Product.objects.none()

        queryset = Product.objects.filter(seller=self.request.user)

        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter == 'active':
            queryset = queryset.filter(is_active=True)
        elif status_filter == 'inactive':
            queryset = queryset.filter(is_active=False)
        elif status_filter == 'featured':
            queryset = queryset.filter(is_featured=True)
        elif status_filter == 'low_stock':
            queryset = queryset.filter(
                stock_quantity__lte=F('low_stock_threshold'),
                track_inventory=True
            )

        # Search functionality
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(sku__icontains=search)
            )

        # Category filter
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category_id=category)

        return queryset.order_by('-created_at')

    def perform_create(self, serializer):
        if self.request.user.role != 'trader':
            raise permissions.PermissionDenied("Only traders can create products")
        serializer.save(seller=self.request.user)


class TraderProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update, or delete a trader's product
    """
    serializer_class = ProductDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.role != 'trader':
            return Product.objects.none()
        return Product.objects.filter(seller=self.request.user)

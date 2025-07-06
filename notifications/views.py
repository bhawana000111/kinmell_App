from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Count, Q
from .models import Notification, NotificationPreference, PriceAlert, StockAlert
from .serializers import (
    NotificationSerializer, NotificationPreferenceSerializer,
    PriceAlertSerializer, StockAlertSerializer, CreatePriceAlertSerializer,
    CreateStockAlertSerializer, NotificationStatsSerializer
)


class NotificationListView(generics.ListAPIView):
    """List user's notifications"""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')


class NotificationDetailView(generics.RetrieveUpdateAPIView):
    """Retrieve and update notification"""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        # Mark as read when accessed
        if not serializer.instance.is_read:
            serializer.save(is_read=True, read_at=timezone.now())
        else:
            serializer.save()


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    """Mark notification as read"""
    try:
        notification = Notification.objects.get(
            id=notification_id,
            user=request.user
        )
        
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save()
        
        return Response({'message': 'Notification marked as read'})
        
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found'}, status=404)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_all_read(request):
    """Mark all notifications as read"""
    updated = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True, read_at=timezone.now())
    
    return Response({'message': f'{updated} notifications marked as read'})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_notification(request, notification_id):
    """Delete notification"""
    try:
        notification = Notification.objects.get(
            id=notification_id,
            user=request.user
        )
        notification.delete()
        return Response({'message': 'Notification deleted'})
        
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found'}, status=404)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def clear_all_notifications(request):
    """Clear all notifications"""
    deleted_count = Notification.objects.filter(user=request.user).count()
    Notification.objects.filter(user=request.user).delete()
    
    return Response({'message': f'{deleted_count} notifications cleared'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_stats(request):
    """Get notification statistics"""
    user = request.user
    
    notifications = Notification.objects.filter(user=user)
    total_notifications = notifications.count()
    unread_count = notifications.filter(is_read=False).count()
    
    # Notification types breakdown
    notification_types = notifications.values('notification_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    types_dict = {item['notification_type']: item['count'] for item in notification_types}
    
    # Recent notifications
    recent_notifications = notifications.order_by('-created_at')[:5]
    
    data = {
        'total_notifications': total_notifications,
        'unread_count': unread_count,
        'notification_types': types_dict,
        'recent_notifications': NotificationSerializer(recent_notifications, many=True).data
    }
    
    return Response(data)


class NotificationPreferenceView(generics.RetrieveUpdateAPIView):
    """Get and update notification preferences"""
    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        preference, created = NotificationPreference.objects.get_or_create(
            user=self.request.user
        )
        return preference


class PriceAlertListView(generics.ListAPIView):
    """List user's price alerts"""
    serializer_class = PriceAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PriceAlert.objects.filter(user=self.request.user).order_by('-created_at')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_price_alert(request):
    """Create a price alert"""
    serializer = CreatePriceAlertSerializer(data=request.data)
    
    if serializer.is_valid():
        from products.models import Product, ProductVariant
        
        product_id = serializer.validated_data['product_id']
        variant_id = serializer.validated_data.get('variant_id')
        target_price = serializer.validated_data['target_price']
        
        # Check if alert already exists
        existing_alert = PriceAlert.objects.filter(
            user=request.user,
            product_id=product_id,
            variant_id=variant_id,
            is_active=True
        ).first()
        
        if existing_alert:
            # Update existing alert
            existing_alert.target_price = target_price
            existing_alert.is_triggered = False
            existing_alert.triggered_at = None
            existing_alert.save()
            
            alert_serializer = PriceAlertSerializer(existing_alert)
            return Response(alert_serializer.data)
        
        # Create new alert
        product = Product.objects.get(id=product_id)
        variant = None
        if variant_id:
            variant = ProductVariant.objects.get(id=variant_id)
        
        price_alert = PriceAlert.objects.create(
            user=request.user,
            product=product,
            variant=variant,
            target_price=target_price
        )
        
        alert_serializer = PriceAlertSerializer(price_alert)
        return Response(alert_serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PriceAlertDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete price alert"""
    serializer_class = PriceAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PriceAlert.objects.filter(user=self.request.user)


class StockAlertListView(generics.ListAPIView):
    """List user's stock alerts"""
    serializer_class = StockAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return StockAlert.objects.filter(user=self.request.user).order_by('-created_at')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_stock_alert(request):
    """Create a stock alert"""
    serializer = CreateStockAlertSerializer(data=request.data)
    
    if serializer.is_valid():
        from products.models import Product, ProductVariant
        
        product_id = serializer.validated_data['product_id']
        variant_id = serializer.validated_data.get('variant_id')
        
        # Check if alert already exists
        existing_alert = StockAlert.objects.filter(
            user=request.user,
            product_id=product_id,
            variant_id=variant_id,
            is_active=True
        ).first()
        
        if existing_alert:
            return Response(
                {'message': 'Stock alert already exists for this product'},
                status=status.HTTP_200_OK
            )
        
        # Create new alert
        product = Product.objects.get(id=product_id)
        variant = None
        if variant_id:
            variant = ProductVariant.objects.get(id=variant_id)
        
        stock_alert = StockAlert.objects.create(
            user=request.user,
            product=product,
            variant=variant
        )
        
        alert_serializer = StockAlertSerializer(stock_alert)
        return Response(alert_serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StockAlertDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete stock alert"""
    serializer_class = StockAlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return StockAlert.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_price_alert(request, alert_id):
    """Toggle price alert active status"""
    try:
        price_alert = PriceAlert.objects.get(
            id=alert_id,
            user=request.user
        )
        
        price_alert.is_active = not price_alert.is_active
        price_alert.save()
        
        status_text = 'activated' if price_alert.is_active else 'deactivated'
        return Response({'message': f'Price alert {status_text}'})
        
    except PriceAlert.DoesNotExist:
        return Response({'error': 'Price alert not found'}, status=404)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_stock_alert(request, alert_id):
    """Toggle stock alert active status"""
    try:
        stock_alert = StockAlert.objects.get(
            id=alert_id,
            user=request.user
        )
        
        stock_alert.is_active = not stock_alert.is_active
        stock_alert.save()
        
        status_text = 'activated' if stock_alert.is_active else 'deactivated'
        return Response({'message': f'Stock alert {status_text}'})
        
    except StockAlert.DoesNotExist:
        return Response({'error': 'Stock alert not found'}, status=404)

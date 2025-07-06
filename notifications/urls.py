from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    # Notifications
    path('', views.NotificationListView.as_view(), name='notification-list'),
    path('<uuid:pk>/', views.NotificationDetailView.as_view(), name='notification-detail'),
    path('<uuid:notification_id>/read/', views.mark_notification_read, name='mark-notification-read'),
    path('<uuid:notification_id>/delete/', views.delete_notification, name='delete-notification'),
    path('mark-all-read/', views.mark_all_read, name='mark-all-read'),
    path('clear-all/', views.clear_all_notifications, name='clear-all-notifications'),
    path('stats/', views.notification_stats, name='notification-stats'),
    
    # Notification Preferences
    path('preferences/', views.NotificationPreferenceView.as_view(), name='notification-preferences'),
    
    # Price Alerts
    path('price-alerts/', views.PriceAlertListView.as_view(), name='price-alert-list'),
    path('price-alerts/create/', views.create_price_alert, name='create-price-alert'),
    path('price-alerts/<uuid:pk>/', views.PriceAlertDetailView.as_view(), name='price-alert-detail'),
    path('price-alerts/<uuid:alert_id>/toggle/', views.toggle_price_alert, name='toggle-price-alert'),
    
    # Stock Alerts
    path('stock-alerts/', views.StockAlertListView.as_view(), name='stock-alert-list'),
    path('stock-alerts/create/', views.create_stock_alert, name='create-stock-alert'),
    path('stock-alerts/<uuid:pk>/', views.StockAlertDetailView.as_view(), name='stock-alert-detail'),
    path('stock-alerts/<uuid:alert_id>/toggle/', views.toggle_stock_alert, name='toggle-stock-alert'),
]

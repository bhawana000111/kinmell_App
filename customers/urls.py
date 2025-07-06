from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    # Customer dashboard
    path('dashboard/', views.CustomerDashboardView.as_view(), name='customer-dashboard'),

    # Order management
    path('orders/', views.CustomerOrderHistoryView.as_view(), name='customer-orders'),

    # Reviews
    path('reviews/', views.CustomerReviewListView.as_view(), name='customer-reviews'),

    # Wishlist
    path('wishlist/', views.CustomerWishlistView.as_view(), name='customer-wishlist'),

    # Notifications
    path('notifications/', views.CustomerNotificationsView.as_view(), name='customer-notifications'),

    # Analytics
    path('analytics/', views.CustomerAnalyticsView.as_view(), name='customer-analytics'),
]

from django.urls import path
from . import views

app_name = 'traders'

urlpatterns = [
    # Trader management endpoints (for admins)
    path('pending/', views.PendingTradersView.as_view(), name='pending_traders'),
    path('<int:pk>/approve/', views.ApproveTraderView.as_view(), name='approve_trader'),
    path('<int:pk>/reject/', views.RejectTraderView.as_view(), name='reject_trader'),
    path('list/', views.TraderListView.as_view(), name='trader_list'),

    # Trader dashboard and management
    path('dashboard/', views.TraderDashboardView.as_view(), name='trader-dashboard'),
    path('products/', views.TraderProductListView.as_view(), name='trader-products'),
    path('products/<uuid:pk>/', views.TraderProductDetailView.as_view(), name='trader-product-detail'),
]

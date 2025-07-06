from django.urls import path
from . import views

app_name = 'admin_dashboard'

urlpatterns = [
    # Admin dashboard
    path('dashboard/', views.AdminDashboardView.as_view(), name='admin-dashboard'),
    
    # User management
    path('users/', views.AdminUserManagementView.as_view(), name='admin-users'),
    path('users/<int:user_id>/toggle-status/', views.toggle_user_status, name='toggle-user-status'),
    
    # Product management
    path('products/', views.AdminProductManagementView.as_view(), name='admin-products'),
    path('products/bulk-approve/', views.bulk_approve_products, name='bulk-approve-products'),
    
    # Analytics
    path('analytics/', views.admin_analytics, name='admin-analytics'),
]

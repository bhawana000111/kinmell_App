from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication endpoints
    path('login/', views.CustomTokenObtainPairView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    
    # Registration endpoints
    path('register/', views.UserRegistrationView.as_view(), name='user_register'),
    path('register/trader/', views.TraderRegistrationView.as_view(), name='trader_register'),
    
    # Profile endpoints
    path('profile/', views.UserProfileView.as_view(), name='user_profile'),
    path('trader/profile/', views.TraderProfileView.as_view(), name='trader_profile'),
    
    # Password reset endpoints
    path('password/reset/', views.PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('password/reset/<str:uidb64>/<str:token>/', views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    
    # User status
    path('status/', views.user_status, name='user_status'),

    # Frontend views
    path('login-page/', views.login_page, name='login_page'),
    path('register-page/', views.register_page, name='register_page'),
    path('trader-register-page/', views.trader_register_page, name='trader_register_page'),

    # Frontend form handlers
    path('frontend/login/', views.frontend_login, name='frontend_login'),
    path('frontend/register/', views.frontend_register, name='frontend_register'),
    path('frontend/trader-register/', views.frontend_trader_register, name='frontend_trader_register'),
    path('frontend/logout/', views.frontend_logout, name='frontend_logout'),
]

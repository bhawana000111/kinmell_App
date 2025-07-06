from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # PayPal payment endpoints
    path('create-payment/', views.CreatePaymentView.as_view(), name='create-payment'),
    path('paypal/success/', views.PayPalSuccessView.as_view(), name='paypal-success'),
    path('paypal/cancel/', views.PayPalCancelView.as_view(), name='paypal-cancel'),
    
    # Coupon validation
    path('validate-coupon/', views.ValidateCouponView.as_view(), name='validate-coupon'),
]

from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Shipping Addresses
    path('addresses/', views.ShippingAddressListCreateView.as_view(), name='address-list-create'),
    path('addresses/<uuid:pk>/', views.ShippingAddressDetailView.as_view(), name='address-detail'),
    path('addresses/<uuid:address_id>/set-default/', views.set_default_address, name='set-default-address'),
    
    # Cart
    path('cart/', views.CartView.as_view(), name='cart-detail'),
    path('cart/add/', views.add_to_cart, name='add-to-cart'),
    path('cart/items/<uuid:item_id>/update/', views.update_cart_item, name='update-cart-item'),
    path('cart/items/<uuid:item_id>/remove/', views.remove_from_cart, name='remove-from-cart'),
    path('cart/clear/', views.clear_cart, name='clear-cart'),
    
    # Orders
    path('', views.OrderListView.as_view(), name='order-list'),
    path('create/', views.create_order, name='create-order'),
    path('<uuid:pk>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('<uuid:order_id>/cancel/', views.cancel_order, name='cancel-order'),
    
    # Coupons
    path('coupons/validate/', views.validate_coupon, name='validate-coupon'),
    
    # Order Tracking (public)
    path('track/<str:order_number>/', views.track_order, name='track-order'),

    # Invoice Download
    path('<uuid:order_id>/invoice/', views.download_invoice, name='download-invoice'),
    path('<uuid:order_id>/invoice/api/', views.download_invoice_api, name='download-invoice-api'),
]

from django.shortcuts import render
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response


def home(request):
    """Homepage view"""
    return render(request, 'index.html')


@api_view(['GET'])
@permission_classes([])
def api_status(request):
    """API status endpoint"""
    return Response({
        'status': 'success',
        'message': 'Kinmel Ecommerce API is running',
        'version': '1.0.0',
        'features': [
            'Advanced Product Catalog',
            'Order Management System',
            'Review & Q&A System',
            'Wishlist & Comparison',
            'Smart Notifications',
            'Trader Management',
            'JWT Authentication'
        ]
    })


def api_docs(request):
    """API documentation page"""
    endpoints = {
        'Authentication': [
            'POST /api/auth/register/',
            'POST /api/auth/login/',
            'POST /api/auth/logout/',
            'POST /api/auth/token/refresh/',
        ],
        'Products': [
            'GET /api/products/categories/',
            'GET /api/products/',
            'GET /api/products/{id}/',
            'POST /api/products/create/',
            'GET /api/products/search/',
        ],
        'Orders': [
            'GET /api/orders/cart/',
            'POST /api/orders/cart/add/',
            'PUT /api/orders/cart/update/{item_id}/',
            'DELETE /api/orders/cart/remove/{item_id}/',
            'POST /api/orders/create/',
            'GET /api/orders/my-orders/',
        ],
        'Reviews': [
            'GET /api/reviews/products/{product_id}/reviews/',
            'POST /api/reviews/create/',
            'GET /api/reviews/products/{product_id}/questions/',
            'POST /api/reviews/questions/create/',
        ],
        'Wishlist': [
            'GET /api/wishlist/',
            'POST /api/wishlist/add/',
            'DELETE /api/wishlist/items/{item_id}/remove/',
            'GET /api/wishlist/comparisons/',
        ],
        'Notifications': [
            'GET /api/notifications/',
            'POST /api/notifications/price-alerts/create/',
            'POST /api/notifications/stock-alerts/create/',
            'GET /api/notifications/preferences/',
        ]
    }
    
    return render(request, 'api_docs.html', {'endpoints': endpoints})

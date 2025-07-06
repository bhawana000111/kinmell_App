from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404, render
from django.db import transaction
from django.utils import timezone
from django.http import HttpResponse, Http404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from decimal import Decimal
from .models import (
    ShippingAddress, Cart, CartItem, Order, OrderItem, 
    OrderStatusHistory, Coupon, CouponUsage
)
from .serializers import (
    ShippingAddressSerializer, CartSerializer, CartItemSerializer,
    OrderSerializer, OrderCreateSerializer, CouponSerializer,
    CouponValidationSerializer, OrderTrackingSerializer
)


class ShippingAddressListCreateView(generics.ListCreateAPIView):
    """List and create shipping addresses"""
    serializer_class = ShippingAddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ShippingAddress.objects.filter(user=self.request.user).order_by('-is_default', '-created_at')


class ShippingAddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete shipping address"""
    serializer_class = ShippingAddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ShippingAddress.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def set_default_address(request, address_id):
    """Set default shipping address"""
    try:
        # Remove default from all addresses
        ShippingAddress.objects.filter(user=request.user).update(is_default=False)
        
        # Set new default
        address = ShippingAddress.objects.get(id=address_id, user=request.user)
        address.is_default = True
        address.save()
        
        return Response({'message': 'Default address updated successfully'})
    except ShippingAddress.DoesNotExist:
        return Response({'error': 'Address not found'}, status=404)


class CartView(generics.RetrieveAPIView):
    """Get current user's cart"""
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        cart, created = Cart.objects.get_or_create(user=self.request.user)
        return cart


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    """Add item to cart"""
    serializer = CartItemSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        cart, created = Cart.objects.get_or_create(user=request.user)
        
        # Check if item already exists in cart
        product_id = serializer.validated_data['product_id']
        variant_id = serializer.validated_data.get('variant_id')
        
        existing_item = cart.items.filter(
            product_id=product_id,
            variant_id=variant_id
        ).first()
        
        if existing_item:
            # Update quantity
            existing_item.quantity += serializer.validated_data['quantity']
            existing_item.save()
            item_serializer = CartItemSerializer(existing_item)
        else:
            # Create new item
            from products.models import Product, ProductVariant
            product = Product.objects.get(id=product_id)
            variant = None
            if variant_id:
                variant = ProductVariant.objects.get(id=variant_id)
            
            cart_item = CartItem.objects.create(
                cart=cart,
                product=product,
                variant=variant,
                quantity=serializer.validated_data['quantity']
            )
            item_serializer = CartItemSerializer(cart_item)
        
        return Response(item_serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_cart_item(request, item_id):
    """Update cart item quantity"""
    try:
        cart_item = CartItem.objects.get(
            id=item_id, 
            cart__user=request.user
        )
        
        quantity = request.data.get('quantity', 0)
        if quantity <= 0:
            cart_item.delete()
            return Response({'message': 'Item removed from cart'})
        
        cart_item.quantity = quantity
        cart_item.save()
        
        serializer = CartItemSerializer(cart_item)
        return Response(serializer.data)
        
    except CartItem.DoesNotExist:
        return Response({'error': 'Cart item not found'}, status=404)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_from_cart(request, item_id):
    """Remove item from cart"""
    try:
        cart_item = CartItem.objects.get(
            id=item_id, 
            cart__user=request.user
        )
        cart_item.delete()
        return Response({'message': 'Item removed from cart'})
        
    except CartItem.DoesNotExist:
        return Response({'error': 'Cart item not found'}, status=404)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def clear_cart(request):
    """Clear all items from cart"""
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart.items.all().delete()
    return Response({'message': 'Cart cleared successfully'})


class OrderListView(generics.ListAPIView):
    """List user's orders"""
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')


class OrderDetailView(generics.RetrieveAPIView):
    """Get order details"""
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_order(request):
    """Create order from cart"""
    serializer = OrderCreateSerializer(data=request.data, context={'request': request})
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    user = request.user
    
    # Get cart
    try:
        cart = Cart.objects.get(user=user)
        if not cart.items.exists():
            return Response({'error': 'Cart is empty'}, status=status.HTTP_400_BAD_REQUEST)
    except Cart.DoesNotExist:
        return Response({'error': 'Cart not found'}, status=status.HTTP_400_BAD_REQUEST)
    
    with transaction.atomic():
        # Get shipping address
        shipping_address = ShippingAddress.objects.get(
            id=serializer.validated_data['shipping_address_id'],
            user=user
        )
        
        # Calculate totals
        subtotal = cart.subtotal
        tax_amount = Decimal('0.00')  # Calculate based on your tax logic
        shipping_cost = Decimal('10.00')  # Calculate based on shipping method
        discount_amount = Decimal('0.00')
        
        # Apply coupon if provided
        coupon = None
        if serializer.validated_data.get('coupon_code'):
            coupon = Coupon.objects.get(code=serializer.validated_data['coupon_code'])
            discount_amount = coupon.calculate_discount(subtotal)
        
        total_amount = subtotal + tax_amount + shipping_cost - discount_amount
        
        # Create order
        order = Order.objects.create(
            user=user,
            status='pending',
            payment_status='pending',
            subtotal=subtotal,
            tax_amount=tax_amount,
            shipping_cost=shipping_cost,
            discount_amount=discount_amount,
            total_amount=total_amount,
            shipping_address=shipping_address,
            payment_method=serializer.validated_data['payment_method'],
            customer_notes=serializer.validated_data.get('customer_notes', '')
        )
        
        # Create order items
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                variant=cart_item.variant,
                product_title=cart_item.product.title,
                product_sku=cart_item.product.sku,
                variant_info=str(cart_item.variant) if cart_item.variant else '',
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price
            )
        
        # Create status history
        OrderStatusHistory.objects.create(
            order=order,
            status='pending',
            notes='Order created',
            changed_by=user
        )
        
        # Record coupon usage
        if coupon:
            CouponUsage.objects.create(
                coupon=coupon,
                user=user,
                order=order,
                discount_amount=discount_amount
            )
        
        # Clear cart
        cart.items.all().delete()
        
        # Return order details
        order_serializer = OrderSerializer(order)
        return Response(order_serializer.data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_order(request, order_id):
    """Cancel an order"""
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        
        if not order.can_be_cancelled:
            return Response(
                {'error': 'Order cannot be cancelled'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = 'cancelled'
        order.save()
        
        # Create status history
        OrderStatusHistory.objects.create(
            order=order,
            status='cancelled',
            notes='Order cancelled by customer',
            changed_by=request.user
        )
        
        return Response({'message': 'Order cancelled successfully'})
        
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def validate_coupon(request):
    """Validate coupon code"""
    serializer = CouponValidationSerializer(data=request.data)
    
    if serializer.is_valid():
        code = serializer.validated_data['code']
        cart_total = serializer.validated_data.get('cart_total', Decimal('0'))
        
        try:
            coupon = Coupon.objects.get(code=code)
            
            if not coupon.is_valid:
                return Response({'error': 'Coupon is not valid'}, status=400)
            
            # Check minimum amount
            if coupon.minimum_amount and cart_total < coupon.minimum_amount:
                return Response({
                    'error': f'Minimum order amount of ${coupon.minimum_amount} required'
                }, status=400)
            
            # Calculate discount
            discount = coupon.calculate_discount(cart_total)
            
            return Response({
                'valid': True,
                'coupon': CouponSerializer(coupon).data,
                'discount_amount': discount
            })
            
        except Coupon.DoesNotExist:
            return Response({'error': 'Invalid coupon code'}, status=400)
    
    return Response(serializer.errors, status=400)


@api_view(['GET'])
def track_order(request, order_number):
    """Track order by order number (public endpoint)"""
    try:
        order = Order.objects.get(order_number=order_number)
        serializer = OrderTrackingSerializer(order)
        return Response(serializer.data)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)


@login_required
@require_http_methods(["GET"])
def download_invoice(request, order_id):
    """
    Download PDF invoice for an order
    Only the order owner can download their invoice
    """
    try:
        order = Order.objects.get(id=order_id, user=request.user)

        # Only allow invoice download for paid orders
        if not order.is_paid:
            raise Http404("Invoice not available for unpaid orders")

        return order.get_invoice_response()

    except Order.DoesNotExist:
        raise Http404("Order not found")


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_invoice_api(request, order_id):
    """
    API endpoint to download PDF invoice for an order
    """
    try:
        order = Order.objects.get(id=order_id, user=request.user)

        # Only allow invoice download for paid orders
        if not order.is_paid:
            return Response({'error': 'Invoice not available for unpaid orders'}, status=400)

        return order.get_invoice_response()

    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

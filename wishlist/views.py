from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.shortcuts import get_object_or_404
from .models import Wishlist, WishlistItem, WishlistShare, ComparisonList, RecentlyViewed
from .serializers import (
    WishlistSerializer, WishlistItemSerializer, WishlistShareSerializer,
    ComparisonListSerializer, RecentlyViewedSerializer, AddToWishlistSerializer,
    AddToComparisonSerializer
)


class WishlistView(generics.RetrieveAPIView):
    """Get current user's wishlist"""
    serializer_class = WishlistSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        wishlist, created = Wishlist.objects.get_or_create(user=self.request.user)
        return wishlist


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_wishlist(request):
    """Add item to wishlist"""
    serializer = AddToWishlistSerializer(data=request.data)
    
    if serializer.is_valid():
        wishlist, created = Wishlist.objects.get_or_create(user=request.user)
        
        # Check if item already exists in wishlist
        product_id = serializer.validated_data['product_id']
        variant_id = serializer.validated_data.get('variant_id')
        
        existing_item = wishlist.items.filter(
            product_id=product_id,
            variant_id=variant_id
        ).first()
        
        if existing_item:
            return Response(
                {'message': 'Item already in wishlist'}, 
                status=status.HTTP_200_OK
            )
        
        # Create new wishlist item
        from products.models import Product, ProductVariant
        product = Product.objects.get(id=product_id)
        variant = None
        if variant_id:
            variant = ProductVariant.objects.get(id=variant_id)
        
        wishlist_item = WishlistItem.objects.create(
            wishlist=wishlist,
            product=product,
            variant=variant,
            notes=serializer.validated_data.get('notes', '')
        )
        
        item_serializer = WishlistItemSerializer(wishlist_item)
        return Response(item_serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_from_wishlist(request, item_id):
    """Remove item from wishlist"""
    try:
        wishlist_item = WishlistItem.objects.get(
            id=item_id,
            wishlist__user=request.user
        )
        wishlist_item.delete()
        return Response({'message': 'Item removed from wishlist'})
    except WishlistItem.DoesNotExist:
        return Response({'error': 'Wishlist item not found'}, status=404)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def clear_wishlist(request):
    """Clear all items from wishlist"""
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    wishlist.items.all().delete()
    return Response({'message': 'Wishlist cleared successfully'})


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_wishlist_item(request, item_id):
    """Update wishlist item notes"""
    try:
        wishlist_item = WishlistItem.objects.get(
            id=item_id,
            wishlist__user=request.user
        )
        
        notes = request.data.get('notes', '')
        wishlist_item.notes = notes
        wishlist_item.save()
        
        serializer = WishlistItemSerializer(wishlist_item)
        return Response(serializer.data)
        
    except WishlistItem.DoesNotExist:
        return Response({'error': 'Wishlist item not found'}, status=404)


class WishlistShareListCreateView(generics.ListCreateAPIView):
    """List and create wishlist shares"""
    serializer_class = WishlistShareSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return WishlistShare.objects.filter(wishlist__user=self.request.user)


class WishlistShareDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete wishlist share"""
    serializer_class = WishlistShareSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return WishlistShare.objects.filter(wishlist__user=self.request.user)


@api_view(['GET'])
def shared_wishlist(request, share_token):
    """View shared wishlist (public endpoint)"""
    try:
        wishlist_share = WishlistShare.objects.get(share_token=share_token)
        
        # Check privacy settings
        if wishlist_share.privacy == 'private':
            return Response({'error': 'This wishlist is private'}, status=403)
        
        wishlist = wishlist_share.wishlist
        serializer = WishlistSerializer(wishlist)
        
        return Response({
            'wishlist': serializer.data,
            'owner': wishlist.user.username,
            'allow_purchases': wishlist_share.allow_purchases
        })
        
    except WishlistShare.DoesNotExist:
        return Response({'error': 'Shared wishlist not found'}, status=404)


class ComparisonListView(generics.ListCreateAPIView):
    """List and create comparison lists"""
    serializer_class = ComparisonListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ComparisonList.objects.filter(user=self.request.user).order_by('-created_at')


class ComparisonListDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete comparison list"""
    serializer_class = ComparisonListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ComparisonList.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_comparison(request, list_id):
    """Add product to comparison list"""
    serializer = AddToComparisonSerializer(data=request.data)
    
    if serializer.is_valid():
        try:
            comparison_list = ComparisonList.objects.get(
                id=list_id,
                user=request.user
            )
            
            product_id = serializer.validated_data['product_id']
            
            # Check if product already in comparison
            if comparison_list.products.filter(id=product_id).exists():
                return Response(
                    {'message': 'Product already in comparison list'}, 
                    status=status.HTTP_200_OK
                )
            
            # Add product to comparison
            from products.models import Product
            product = Product.objects.get(id=product_id)
            comparison_list.products.add(product)
            
            return Response({'message': 'Product added to comparison list'})
            
        except ComparisonList.DoesNotExist:
            return Response({'error': 'Comparison list not found'}, status=404)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_from_comparison(request, list_id, product_id):
    """Remove product from comparison list"""
    try:
        comparison_list = ComparisonList.objects.get(
            id=list_id,
            user=request.user
        )
        
        comparison_list.products.remove(product_id)
        return Response({'message': 'Product removed from comparison list'})
        
    except ComparisonList.DoesNotExist:
        return Response({'error': 'Comparison list not found'}, status=404)


class RecentlyViewedView(generics.ListAPIView):
    """List recently viewed products"""
    serializer_class = RecentlyViewedSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RecentlyViewed.objects.filter(
            user=self.request.user
        ).select_related('product').order_by('-viewed_at')[:20]


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def clear_recently_viewed(request):
    """Clear recently viewed products"""
    RecentlyViewed.objects.filter(user=request.user).delete()
    return Response({'message': 'Recently viewed cleared successfully'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def move_to_cart(request, item_id):
    """Move wishlist item to cart"""
    try:
        wishlist_item = WishlistItem.objects.get(
            id=item_id,
            wishlist__user=request.user
        )
        
        # Add to cart
        from orders.models import Cart, CartItem
        cart, created = Cart.objects.get_or_create(user=request.user)
        
        # Check if item already in cart
        existing_cart_item = cart.items.filter(
            product=wishlist_item.product,
            variant=wishlist_item.variant
        ).first()
        
        if existing_cart_item:
            existing_cart_item.quantity += 1
            existing_cart_item.save()
        else:
            CartItem.objects.create(
                cart=cart,
                product=wishlist_item.product,
                variant=wishlist_item.variant,
                quantity=1
            )
        
        # Remove from wishlist
        wishlist_item.delete()
        
        return Response({'message': 'Item moved to cart successfully'})
        
    except WishlistItem.DoesNotExist:
        return Response({'error': 'Wishlist item not found'}, status=404)

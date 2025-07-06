from django.urls import path
from . import views

app_name = 'wishlist'

urlpatterns = [
    # Wishlist
    path('', views.WishlistView.as_view(), name='wishlist-detail'),
    path('add/', views.add_to_wishlist, name='add-to-wishlist'),
    path('items/<uuid:item_id>/remove/', views.remove_from_wishlist, name='remove-from-wishlist'),
    path('items/<uuid:item_id>/update/', views.update_wishlist_item, name='update-wishlist-item'),
    path('items/<uuid:item_id>/move-to-cart/', views.move_to_cart, name='move-to-cart'),
    path('clear/', views.clear_wishlist, name='clear-wishlist'),
    
    # Wishlist Sharing
    path('shares/', views.WishlistShareListCreateView.as_view(), name='wishlist-share-list'),
    path('shares/<uuid:pk>/', views.WishlistShareDetailView.as_view(), name='wishlist-share-detail'),
    path('shared/<str:share_token>/', views.shared_wishlist, name='shared-wishlist'),
    
    # Comparison Lists
    path('comparisons/', views.ComparisonListView.as_view(), name='comparison-list'),
    path('comparisons/<uuid:pk>/', views.ComparisonListDetailView.as_view(), name='comparison-detail'),
    path('comparisons/<uuid:list_id>/add/', views.add_to_comparison, name='add-to-comparison'),
    path('comparisons/<uuid:list_id>/products/<uuid:product_id>/remove/', views.remove_from_comparison, name='remove-from-comparison'),
    
    # Recently Viewed
    path('recently-viewed/', views.RecentlyViewedView.as_view(), name='recently-viewed'),
    path('recently-viewed/clear/', views.clear_recently_viewed, name='clear-recently-viewed'),
]

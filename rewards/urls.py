from django.urls import path
from . import views

app_name = 'rewards'

urlpatterns = [
    # Reward points endpoints
    path('summary/', views.RewardPointsSummaryView.as_view(), name='points-summary'),
    path('redemption-options/', views.RedemptionOptionsView.as_view(), name='redemption-options'),
    path('redeem/', views.RedeemPointsView.as_view(), name='redeem-points'),
]

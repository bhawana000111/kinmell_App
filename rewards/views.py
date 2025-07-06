from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from decimal import Decimal
import logging

from .services import RewardPointsService
from .models import RewardPointsAccount, RewardPointsTransaction, RewardPointsRedemption

logger = logging.getLogger(__name__)


class RewardPointsSummaryView(APIView):
    """
    Get user's reward points summary
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            summary = RewardPointsService.get_user_points_summary(request.user)

            if summary:
                # Convert model instances to dictionaries for JSON response
                recent_transactions = []
                for transaction in summary['recent_transactions']:
                    recent_transactions.append({
                        'id': str(transaction.id),
                        'transaction_type': transaction.get_transaction_type_display(),
                        'points': transaction.points,
                        'balance_after': transaction.balance_after,
                        'description': transaction.description,
                        'created_at': transaction.created_at.isoformat()
                    })

                recent_redemptions = []
                for redemption in summary['recent_redemptions']:
                    recent_redemptions.append({
                        'id': str(redemption.id),
                        'redemption_type': redemption.get_redemption_type_display(),
                        'points_redeemed': redemption.points_redeemed,
                        'value': redemption.value,
                        'status': redemption.get_status_display(),
                        'created_at': redemption.created_at.isoformat()
                    })

                return Response({
                    'current_balance': summary['current_balance'],
                    'total_earned': summary['total_earned'],
                    'total_redeemed': summary['total_redeemed'],
                    'recent_transactions': recent_transactions,
                    'recent_redemptions': recent_redemptions,
                    'account_created': summary['account_created'].isoformat()
                })
            else:
                return Response({'error': 'Unable to retrieve points summary'},
                              status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except Exception as e:
            logger.error(f"Error getting points summary: {str(e)}")
            return Response({'error': 'Failed to retrieve points summary'},
                          status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RedemptionOptionsView(APIView):
    """
    Get available redemption options for user
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            options = RewardPointsService.get_available_redemption_options(request.user)
            return Response({'redemption_options': options})

        except Exception as e:
            logger.error(f"Error getting redemption options: {str(e)}")
            return Response({'error': 'Failed to retrieve redemption options'},
                          status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RedeemPointsView(APIView):
    """
    Redeem points for discount
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            points = int(request.data.get('points', 0))
            order_value = Decimal(str(request.data.get('order_value', 0)))

            if points <= 0:
                return Response({'error': 'Invalid points amount'},
                              status=status.HTTP_400_BAD_REQUEST)

            if order_value <= 0:
                return Response({'error': 'Invalid order value'},
                              status=status.HTTP_400_BAD_REQUEST)

            redemption, error = RewardPointsService.redeem_points_for_discount(
                request.user, points, order_value
            )

            if redemption:
                return Response({
                    'success': True,
                    'redemption_id': str(redemption.id),
                    'points_redeemed': redemption.points_redeemed,
                    'discount_value': redemption.value,
                    'message': f'Successfully redeemed {redemption.points_redeemed} points for ${redemption.value} discount'
                })
            else:
                return Response({'error': error}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"Error redeeming points: {str(e)}")
            return Response({'error': 'Points redemption failed'},
                          status=status.HTTP_500_INTERNAL_SERVER_ERROR)

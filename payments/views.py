from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.generic import View
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from decimal import Decimal
import json
import logging

from .models import Payment
from .services import PayPalService, CouponService
from orders.models import Order, Coupon, CouponUsage

logger = logging.getLogger(__name__)


class CreatePaymentView(APIView):
    """
    Create a PayPal payment for an order
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            order_id = request.data.get('order_id')
            if not order_id:
                return Response({'error': 'Order ID is required'}, status=status.HTTP_400_BAD_REQUEST)

            order = get_object_or_404(Order, id=order_id, user=request.user)

            # Check if payment already exists
            if hasattr(order, 'payment'):
                return Response({'error': 'Payment already exists for this order'}, status=status.HTTP_400_BAD_REQUEST)

            # Create PayPal payment
            paypal_service = PayPalService()
            paypal_payment = paypal_service.create_payment(order, request)

            if paypal_payment:
                # Create payment record
                payment = Payment.objects.create(
                    order=order,
                    user=request.user,
                    payment_method='paypal',
                    amount=order.total_amount,
                    paypal_payment_id=paypal_payment.id,
                    gateway_response=paypal_payment.to_dict()
                )

                # Get approval URL
                approval_url = None
                for link in paypal_payment.links:
                    if link.rel == "approval_url":
                        approval_url = link.href
                        break

                return Response({
                    'payment_id': str(payment.id),
                    'paypal_payment_id': paypal_payment.id,
                    'approval_url': approval_url,
                    'status': 'created'
                })
            else:
                return Response({'error': 'Failed to create PayPal payment'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except Exception as e:
            logger.error(f"Payment creation error: {str(e)}")
            return Response({'error': 'Payment creation failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PayPalSuccessView(View):
    """
    Handle successful PayPal payment return
    """

    @method_decorator(login_required)
    def get(self, request):
        payment_id = request.GET.get('paymentId')
        payer_id = request.GET.get('PayerID')

        if not payment_id or not payer_id:
            messages.error(request, 'Invalid payment parameters')
            return redirect('orders:order-list')

        try:
            # Get payment record
            payment = get_object_or_404(Payment, paypal_payment_id=payment_id, user=request.user)

            # Execute PayPal payment
            paypal_service = PayPalService()
            executed_payment = paypal_service.execute_payment(payment_id, payer_id)

            if executed_payment and executed_payment.state == 'approved':
                # Update payment record
                payment.status = 'completed'
                payment.paypal_payer_id = payer_id
                payment.gateway_response = executed_payment.to_dict()

                # Extract transaction ID
                if executed_payment.transactions:
                    related_resources = executed_payment.transactions[0].related_resources
                    if related_resources and related_resources[0].sale:
                        payment.transaction_id = related_resources[0].sale.id

                payment.save()

                # Update order status
                order = payment.order
                order.payment_status = 'paid'
                order.status = 'processing'
                order.save()

                messages.success(request, f'Payment successful! Order #{order.order_number} is being processed.')
                return redirect('customers:customer-orders')
            else:
                payment.status = 'failed'
                payment.save()
                messages.error(request, 'Payment execution failed')
                return redirect('orders:order-detail', order_id=payment.order.id)

        except Exception as e:
            logger.error(f"PayPal success handling error: {str(e)}")
            messages.error(request, 'Payment processing error')
            return redirect('orders:order-list')


class PayPalCancelView(View):
    """
    Handle cancelled PayPal payment
    """

    @method_decorator(login_required)
    def get(self, request):
        payment_id = request.GET.get('paymentId')

        if payment_id:
            try:
                payment = get_object_or_404(Payment, paypal_payment_id=payment_id, user=request.user)
                payment.status = 'cancelled'
                payment.save()

                messages.info(request, 'Payment was cancelled')
                return redirect('orders:order-detail', order_id=payment.order.id)
            except Exception as e:
                logger.error(f"PayPal cancel handling error: {str(e)}")

        messages.info(request, 'Payment was cancelled')
        return redirect('orders:order-list')


class ValidateCouponView(APIView):
    """
    Validate a coupon code
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            code = request.data.get('code', '').strip().upper()
            order_amount = Decimal(str(request.data.get('order_amount', 0)))

            if not code:
                return Response({'error': 'Coupon code is required'}, status=status.HTTP_400_BAD_REQUEST)

            # Get trader and category IDs from cart (if provided)
            trader_ids = request.data.get('trader_ids', [])
            category_ids = request.data.get('category_ids', [])

            coupon, error = CouponService.validate_coupon(
                code, request.user, order_amount, trader_ids, category_ids
            )

            if coupon:
                discount_amount = coupon.calculate_discount(order_amount)
                return Response({
                    'valid': True,
                    'coupon': {
                        'id': str(coupon.id),
                        'code': coupon.code,
                        'name': coupon.name,
                        'description': coupon.description,
                        'discount_type': coupon.discount_type,
                        'discount_value': coupon.discount_value,
                        'discount_amount': discount_amount
                    }
                })
            else:
                return Response({'valid': False, 'error': error}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.error(f"Coupon validation error: {str(e)}")
            return Response({'error': 'Coupon validation failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

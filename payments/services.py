import paypalrestsdk
from django.conf import settings
from django.urls import reverse
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

class PayPalService:
    """
    PayPal payment processing service
    """
    
    def __init__(self):
        paypalrestsdk.configure({
            "mode": settings.PAYPAL_MODE,  # sandbox or live
            "client_id": settings.PAYPAL_CLIENT_ID,
            "client_secret": settings.PAYPAL_CLIENT_SECRET
        })
    
    def create_payment(self, order, request):
        """
        Create a PayPal payment for an order
        """
        try:
            # Build item list
            items = []
            for item in order.items.all():
                items.append({
                    "name": item.product.name,
                    "sku": str(item.product.id),
                    "price": str(item.unit_price),
                    "currency": "USD",
                    "quantity": item.quantity
                })
            
            # Create payment object
            payment = paypalrestsdk.Payment({
                "intent": "sale",
                "payer": {
                    "payment_method": "paypal"
                },
                "redirect_urls": {
                    "return_url": request.build_absolute_uri(reverse('payments:paypal-success')),
                    "cancel_url": request.build_absolute_uri(reverse('payments:paypal-cancel'))
                },
                "transactions": [{
                    "item_list": {
                        "items": items
                    },
                    "amount": {
                        "total": str(order.total_amount),
                        "currency": "USD",
                        "details": {
                            "subtotal": str(order.subtotal),
                            "tax": str(order.tax_amount),
                            "shipping": str(order.shipping_cost)
                        }
                    },
                    "description": f"Order #{order.order_number}",
                    "custom": str(order.id),  # Store order ID for reference
                    "invoice_number": order.order_number
                }]
            })
            
            if payment.create():
                logger.info(f"PayPal payment created successfully: {payment.id}")
                return payment
            else:
                logger.error(f"PayPal payment creation failed: {payment.error}")
                return None
                
        except Exception as e:
            logger.error(f"PayPal payment creation error: {str(e)}")
            return None
    
    def execute_payment(self, payment_id, payer_id):
        """
        Execute a PayPal payment after user approval
        """
        try:
            payment = paypalrestsdk.Payment.find(payment_id)
            
            if payment.execute({"payer_id": payer_id}):
                logger.info(f"PayPal payment executed successfully: {payment_id}")
                return payment
            else:
                logger.error(f"PayPal payment execution failed: {payment.error}")
                return None
                
        except Exception as e:
            logger.error(f"PayPal payment execution error: {str(e)}")
            return None
    
    def get_payment_details(self, payment_id):
        """
        Get PayPal payment details
        """
        try:
            payment = paypalrestsdk.Payment.find(payment_id)
            return payment
        except Exception as e:
            logger.error(f"PayPal get payment details error: {str(e)}")
            return None
    
    def refund_payment(self, sale_id, amount=None):
        """
        Refund a PayPal payment
        """
        try:
            sale = paypalrestsdk.Sale.find(sale_id)
            
            refund_data = {}
            if amount:
                refund_data = {
                    "amount": {
                        "total": str(amount),
                        "currency": "USD"
                    }
                }
            
            refund = sale.refund(refund_data)
            
            if refund.success():
                logger.info(f"PayPal refund successful: {refund.id}")
                return refund
            else:
                logger.error(f"PayPal refund failed: {refund.error}")
                return None
                
        except Exception as e:
            logger.error(f"PayPal refund error: {str(e)}")
            return None


class CouponService:
    """
    Coupon validation and application service
    """
    
    @staticmethod
    def validate_coupon(code, user, order_amount, trader_ids=None, category_ids=None):
        """
        Validate a coupon code for a user and order
        """
        from orders.models import Coupon, CouponUsage
        from django.utils import timezone
        
        try:
            coupon = Coupon.objects.get(code=code.upper(), is_active=True)
        except Coupon.DoesNotExist:
            return None, "Invalid coupon code"
        
        # Check validity period
        now = timezone.now()
        if not (coupon.valid_from <= now <= coupon.valid_until):
            return None, "Coupon has expired"
        
        # Check usage limits
        if coupon.usage_limit and coupon.used_count >= coupon.usage_limit:
            return None, "Coupon usage limit exceeded"
        
        # Check per-user usage limit
        user_usage_count = CouponUsage.objects.filter(coupon=coupon, user=user).count()
        if user_usage_count >= coupon.usage_limit_per_user:
            return None, "You have already used this coupon"
        
        # Check minimum order amount
        if order_amount < coupon.minimum_order_amount:
            return None, f"Minimum order amount is ${coupon.minimum_order_amount}"
        
        # Check trader restrictions
        if coupon.applicable_to_traders.exists() and trader_ids:
            if not coupon.applicable_to_traders.filter(id__in=trader_ids).exists():
                return None, "Coupon not applicable to items in your cart"
        
        # Check category restrictions
        if coupon.applicable_to_categories.exists() and category_ids:
            if not coupon.applicable_to_categories.filter(id__in=category_ids).exists():
                return None, "Coupon not applicable to items in your cart"
        
        return coupon, None
    
    @staticmethod
    def apply_coupon(coupon, order):
        """
        Apply a coupon to an order
        """
        from orders.models import CouponUsage
        
        discount_amount = coupon.calculate_discount(order.subtotal)
        
        if discount_amount > 0:
            # Create usage record
            CouponUsage.objects.create(
                coupon=coupon,
                user=order.user,
                order=order,
                discount_amount=discount_amount
            )
            
            # Update coupon usage count
            coupon.used_count += 1
            coupon.save()
            
            # Update order with discount
            order.discount_amount = discount_amount
            order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost - discount_amount
            order.save()
            
            return discount_amount
        
        return Decimal('0')

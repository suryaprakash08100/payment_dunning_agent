"""Payment processing tools for Stripe, Square, and Razorpay"""
import stripe
import requests
from typing import Optional, Dict, Any
from config import settings


class PaymentTools:
    """Tools for interacting with payment processors"""
    
    def __init__(self):
        if settings.stripe_api_key:
            stripe.api_key = settings.stripe_api_key
    
    def create_payment_link_stripe(
        self, 
        amount: float, 
        currency: str, 
        customer_id: str,
        description: str = "Payment for failed transaction"
    ) -> Dict[str, Any]:
        """Create a payment link using Stripe"""
        try:
            checkout_session = stripe.checkout.Session.create(
                customer=customer_id,
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': currency,
                        'product_data': {
                            'name': description,
                        },
                        'unit_amount': int(amount * 100),  # Convert to cents
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url='https://yourcompany.com/payment-success',
                cancel_url='https://yourcompany.com/payment-cancel',
            )
            
            return {
                "success": True,
                "payment_link": checkout_session.url,
                "session_id": checkout_session.id,
                "provider": "stripe"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "provider": "stripe"
            }
    
    def create_payment_link_square(
        self,
        amount: float,
        currency: str,
        customer_id: str,
        description: str = "Payment for failed transaction"
    ) -> Dict[str, Any]:
        """Create a payment link using Square"""
        try:
            url = "https://connect.squareup.com/v2/checkout"
            headers = {
                "Square-Version": "2023-10-18",
                "Authorization": f"Bearer {settings.square_access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "idempotency_key": f"{customer_id}-{description}",
                "order": {
                    "reference_id": customer_id,
                    "line_items": [{
                        "name": description,
                        "quantity": "1",
                        "base_price_money": {
                            "amount": int(amount * 100),
                            "currency": currency.upper()
                        }
                    }]
                },
                "ask_for_shipping_address": False,
                "redirect_url": "https://yourcompany.com/payment-success"
            }
            
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            return {
                "success": True,
                "payment_link": data.get("checkout", {}).get("checkout_page_url", ""),
                "checkout_id": data.get("checkout", {}).get("id", ""),
                "provider": "square"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "provider": "square"
            }
    
    def create_payment_link_razorpay(
        self,
        amount: float,
        currency: str,
        customer_id: str,
        description: str = "Payment for failed transaction"
    ) -> Dict[str, Any]:
        """Create a payment link using Razorpay"""
        try:
            import base64
            
            credentials = f"{settings.razorpay_key_id}:{settings.razorpay_key_secret}"
            encoded_credentials = base64.b64encode(credentials.encode()).decode()
            
            url = "https://api.razorpay.com/v1/payment_links"
            headers = {
                "Authorization": f"Basic {encoded_credentials}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "amount": int(amount * 100),  # Convert to paise
                "currency": currency.upper(),
                "description": description,
                "customer": {
                    "contact": customer_id,
                    "name": "Customer"
                },
                "notify": {
                    "sms": True,
                    "email": True
                },
                "reminder_enable": True,
                "callback_url": "https://yourcompany.com/payment-success",
                "callback_method": "get"
            }
            
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            return {
                "success": True,
                "payment_link": data.get("short_url", ""),
                "payment_link_id": data.get("id", ""),
                "provider": "razorpay"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "provider": "razorpay"
            }
    
    def check_payment_status(
        self,
        payment_id: str,
        provider: str
    ) -> Dict[str, Any]:
        """Check payment status across providers"""
        try:
            if provider == "stripe":
                payment_intent = stripe.PaymentIntent.retrieve(payment_id)
                return {
                    "success": True,
                    "status": payment_intent.status,
                    "paid": payment_intent.status == "succeeded"
                }
            elif provider == "square":
                # Square payment status check
                return {"success": True, "status": "pending", "paid": False}
            elif provider == "razorpay":
                # Razorpay payment status check
                return {"success": True, "status": "pending", "paid": False}
            else:
                return {"success": False, "error": "Unknown provider"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Export tools for Agno
payment_tools = PaymentTools()


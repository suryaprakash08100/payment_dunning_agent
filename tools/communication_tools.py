"""Communication tools for WhatsApp and Email"""
from typing import Dict, Any, Optional
from twilio.rest import Client
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from config import settings


class CommunicationTools:
    """Tools for sending messages via WhatsApp and Email"""
    
    def __init__(self):
        self.twilio_client = None
        if settings.twilio_account_sid and settings.twilio_auth_token:
            self.twilio_client = Client(
                settings.twilio_account_sid,
                settings.twilio_auth_token
            )
        
        self.sendgrid_client = None
        if settings.sendgrid_api_key:
            self.sendgrid_client = SendGridAPIClient(settings.sendgrid_api_key)
    
    def send_whatsapp_message(
        self,
        to_number: str,
        message: str,
        payment_link: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send WhatsApp message via Twilio"""
        if not self.twilio_client:
            return {
                "success": False,
                "error": "Twilio not configured"
            }
        
        try:
            # Format message with payment link if provided
            full_message = message
            if payment_link:
                full_message += f"\n\nPayment Link: {payment_link}"
            
            message_obj = self.twilio_client.messages.create(
                body=full_message,
                from_=settings.twilio_whatsapp_number,
                to=f"whatsapp:{to_number}" if not to_number.startswith("whatsapp:") else to_number
            )
            
            return {
                "success": True,
                "message_sid": message_obj.sid,
                "status": message_obj.status,
                "channel": "whatsapp"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "channel": "whatsapp"
            }
    
    def send_email(
        self,
        to_email: str,
        subject: str,
        message: str,
        payment_link: Optional[str] = None,
        html_content: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send email via SendGrid"""
        if not self.sendgrid_client:
            return {
                "success": False,
                "error": "SendGrid not configured"
            }
        
        try:
            # Create HTML content if not provided
            if not html_content:
                html_content = f"""
                <html>
                <body>
                    <p>{message}</p>
                    {f'<p><a href="{payment_link}" style="background-color: #4CAF50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Pay Now</a></p>' if payment_link else ''}
                </body>
                </html>
                """
            
            mail = Mail(
                from_email=settings.from_email,
                to_emails=to_email,
                subject=subject,
                html_content=html_content
            )
            
            response = self.sendgrid_client.send(mail)
            
            return {
                "success": True,
                "status_code": response.status_code,
                "channel": "email"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "channel": "email"
            }
    
    def send_payment_reminder(
        self,
        contact_info: Dict[str, Any],
        payment_link: str,
        attempt_number: int,
        is_final: bool = False
    ) -> Dict[str, Any]:
        """Send payment reminder via preferred channel"""
        results = []
        
        # Determine message content
        if is_final:
            subject = "Final Notice: Payment Required"
            message = f"""
            This is your final notice regarding a failed payment.
            
            Your payment of ${contact_info.get('amount', 'N/A')} failed. 
            Please complete your payment to avoid service interruption.
            
            Attempt: {attempt_number} of {settings.max_retry_attempts}
            """
        else:
            subject = "Payment Reminder"
            message = f"""
            We noticed a payment issue with your account.
            
            Your payment of ${contact_info.get('amount', 'N/A')} failed.
            Please update your payment method or complete payment using the link below.
            
            Attempt: {attempt_number} of {settings.max_retry_attempts}
            """
        
        # Try WhatsApp first (Tier-0)
        if contact_info.get('whatsapp_number'):
            whatsapp_result = self.send_whatsapp_message(
                contact_info['whatsapp_number'],
                message,
                payment_link
            )
            results.append(whatsapp_result)
        
        # Always send email (Tier-0)
        if contact_info.get('email'):
            email_result = self.send_email(
                contact_info['email'],
                subject,
                message,
                payment_link
            )
            results.append(email_result)
        
        return {
            "success": any(r.get("success", False) for r in results),
            "results": results
        }


# Export tools for Agno
communication_tools = CommunicationTools()


"""
Payment Failure (Dunning) Agent using Agno Framework

This agent handles payment failures with:
- Smart retries based on retry policy
- Alternative payment link generation
- Escalation to staff if unresolved
- KPI tracking (recovery %, days-to-recover, involuntary churn)
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from agno import Agent, RunResponse
from agno.tools import Tool
from tools.payment_tools import payment_tools
from tools.communication_tools import communication_tools
from tools.kpi_tools import kpi_tools
from config import settings


class DunningAgent:
    """Payment Failure (Dunning) Agent"""
    
    def __init__(self):
        self.agent = self._create_agent()
        self.retry_policy = {
            "max_attempts": settings.max_retry_attempts,
            "interval_days": settings.retry_interval_days,
            "final_notice_days": settings.final_notice_days
        }
    
    def _create_agent(self) -> Agent:
        """Create the Agno agent with tools and instructions"""
        
        # Define tools for the agent
        tools = [
            Tool(
                name="create_payment_link",
                description="Create a payment link using Stripe, Square, or Razorpay",
                func=self._create_payment_link_tool
            ),
            Tool(
                name="send_payment_reminder",
                description="Send payment reminder via WhatsApp or Email",
                func=self._send_payment_reminder_tool
            ),
            Tool(
                name="log_payment_failure",
                description="Log a payment failure event for KPI tracking",
                func=self._log_payment_failure_tool
            ),
            Tool(
                name="update_recovery_status",
                description="Update recovery status when payment is resolved",
                func=self._update_recovery_status_tool
            ),
            Tool(
                name="escalate_to_staff",
                description="Escalate unresolved payment to staff",
                func=self._escalate_to_staff_tool
            ),
            Tool(
                name="get_kpi_metrics",
                description="Get KPI metrics: recovery %, days-to-recover, involuntary churn",
                func=self._get_kpi_metrics_tool
            ),
            Tool(
                name="check_payment_status",
                description="Check if a payment has been completed",
                func=self._check_payment_status_tool
            )
        ]
        
        # Create agent with instructions
        agent = Agent(
            name="DunningAgent",
            model=settings.agno_model_name,
            provider=settings.agno_model_provider,
            instructions="""
            You are a Payment Failure (Dunning) Agent responsible for:
            
            1. Handling payment failure events with smart retry logic
            2. Creating alternative payment links via Stripe/Square/Razorpay
            3. Sending payment reminders via WhatsApp/Email
            4. Escalating unresolved payments to staff after max attempts
            5. Tracking KPIs: recovery percentage, days-to-recover, involuntary churn
            
            Workflow:
            - When a payment_failed event is received:
              1. Log the failure event
              2. Create a payment link using the appropriate provider
              3. Send payment reminder (attempt 1)
              4. Schedule retries based on retry policy
              5. After max attempts, send final notice
              6. If still unresolved, escalate to staff
            
            Always be professional and helpful in communications.
            Track all actions for KPI reporting.
            """,
            tools=tools,
            markdown=True
        )
        
        return agent
    
    # Tool implementations
    def _create_payment_link_tool(
        self,
        amount: float,
        currency: str,
        customer_id: str,
        provider: str = "stripe",
        description: str = "Payment for failed transaction"
    ) -> str:
        """Tool wrapper for creating payment links"""
        if provider.lower() == "stripe":
            result = payment_tools.create_payment_link_stripe(
                amount, currency, customer_id, description
            )
        elif provider.lower() == "square":
            result = payment_tools.create_payment_link_square(
                amount, currency, customer_id, description
            )
        elif provider.lower() == "razorpay":
            result = payment_tools.create_payment_link_razorpay(
                amount, currency, customer_id, description
            )
        else:
            return f"Error: Unknown provider {provider}"
        
        if result.get("success"):
            return f"Payment link created: {result.get('payment_link')} (Provider: {result.get('provider')})"
        else:
            return f"Error creating payment link: {result.get('error')}"
    
    def _send_payment_reminder_tool(
        self,
        contact_info: Dict[str, Any],
        payment_link: str,
        attempt_number: int,
        is_final: bool = False
    ) -> str:
        """Tool wrapper for sending payment reminders"""
        result = communication_tools.send_payment_reminder(
            contact_info, payment_link, attempt_number, is_final
        )
        
        if result.get("success"):
            channels = [r.get("channel") for r in result.get("results", [])]
            return f"Payment reminder sent via: {', '.join(channels)}"
        else:
            return f"Error sending reminder: {result.get('error', 'Unknown error')}"
    
    def _log_payment_failure_tool(
        self,
        member_id: str,
        payment_id: str,
        amount: float,
        currency: str,
        provider: str,
        failure_reason: str = None
    ) -> str:
        """Tool wrapper for logging payment failures"""
        result = kpi_tools.log_payment_failure(
            member_id, payment_id, amount, currency, provider, failure_reason
        )
        
        if result.get("success"):
            return f"Payment failure logged (Event ID: {result.get('event_id')})"
        else:
            return f"Error logging failure: {result.get('error')}"
    
    def _update_recovery_status_tool(
        self,
        event_id: int,
        resolved: bool = True,
        recovery_attempts: int = None
    ) -> str:
        """Tool wrapper for updating recovery status"""
        result = kpi_tools.update_recovery_status(
            event_id, resolved, recovery_attempts
        )
        
        if result.get("success"):
            status = "resolved" if resolved else "updated"
            days = result.get("days_to_recover", "N/A")
            return f"Recovery status {status} (Event ID: {event_id}, Days to recover: {days})"
        else:
            return f"Error updating status: {result.get('error')}"
    
    def _escalate_to_staff_tool(self, event_id: int) -> str:
        """Tool wrapper for escalating to staff"""
        result = kpi_tools.escalate_to_staff(event_id)
        
        if result.get("success"):
            return f"Payment escalated to staff (Event ID: {event_id})"
        else:
            return f"Error escalating: {result.get('error')}"
    
    def _get_kpi_metrics_tool(
        self,
        start_date: str = None,
        end_date: str = None
    ) -> str:
        """Tool wrapper for getting KPI metrics"""
        start = datetime.fromisoformat(start_date) if start_date else None
        end = datetime.fromisoformat(end_date) if end_date else None
        
        recovery = kpi_tools.calculate_recovery_percentage(start, end)
        days_to_recover = kpi_tools.calculate_avg_days_to_recover(start, end)
        churn = kpi_tools.calculate_involuntary_churn(start, end)
        
        metrics = f"""
        KPI Metrics:
        - Recovery Percentage: {recovery.get('recovery_percentage', 0)}% ({recovery.get('resolved_failures', 0)}/{recovery.get('total_failures', 0)})
        - Avg Days to Recover: {days_to_recover.get('avg_days_to_recover', 0)} days
        - Involuntary Churn Rate: {churn.get('churn_rate', 0)}% ({churn.get('involuntary_churn_count', 0)}/{churn.get('total_escalated', 0)})
        """
        
        return metrics
    
    def _check_payment_status_tool(
        self,
        payment_id: str,
        provider: str
    ) -> str:
        """Tool wrapper for checking payment status"""
        result = payment_tools.check_payment_status(payment_id, provider)
        
        if result.get("success"):
            status = result.get("status", "unknown")
            paid = result.get("paid", False)
            return f"Payment status: {status} (Paid: {paid})"
        else:
            return f"Error checking status: {result.get('error')}"
    
    # Main workflow methods
    def handle_payment_failure(
        self,
        payment_event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Main handler for payment failure events
        
        Expected payment_event structure:
        {
            "member_id": "member_123",
            "payment_id": "pay_123",
            "amount": 99.99,
            "currency": "USD",
            "provider": "stripe",
            "failure_reason": "insufficient_funds",
            "contact": {
                "email": "customer@example.com",
                "whatsapp_number": "+1234567890"
            }
        }
        """
        try:
            # Step 1: Log the payment failure
            log_result = kpi_tools.log_payment_failure(
                member_id=payment_event["member_id"],
                payment_id=payment_event["payment_id"],
                amount=payment_event["amount"],
                currency=payment_event.get("currency", "USD"),
                provider=payment_event["provider"],
                failure_reason=payment_event.get("failure_reason")
            )
            
            if not log_result.get("success"):
                return {"success": False, "error": "Failed to log payment failure"}
            
            event_id = log_result["event_id"]
            
            # Step 2: Create payment link
            provider = payment_event["provider"].lower()
            payment_link_result = None
            
            if provider == "stripe":
                payment_link_result = payment_tools.create_payment_link_stripe(
                    payment_event["amount"],
                    payment_event.get("currency", "USD"),
                    payment_event["member_id"],
                    f"Payment for failed transaction {payment_event['payment_id']}"
                )
            elif provider == "square":
                payment_link_result = payment_tools.create_payment_link_square(
                    payment_event["amount"],
                    payment_event.get("currency", "USD"),
                    payment_event["member_id"],
                    f"Payment for failed transaction {payment_event['payment_id']}"
                )
            elif provider == "razorpay":
                payment_link_result = payment_tools.create_payment_link_razorpay(
                    payment_event["amount"],
                    payment_event.get("currency", "USD"),
                    payment_event["member_id"],
                    f"Payment for failed transaction {payment_event['payment_id']}"
                )
            
            if not payment_link_result or not payment_link_result.get("success"):
                return {
                    "success": False,
                    "error": "Failed to create payment link",
                    "event_id": event_id
                }
            
            payment_link = payment_link_result["payment_link"]
            
            # Step 3: Send initial payment reminder
            contact_info = payment_event.get("contact", {})
            contact_info["amount"] = payment_event["amount"]
            
            reminder_result = communication_tools.send_payment_reminder(
                contact_info=contact_info,
                payment_link=payment_link,
                attempt_number=1,
                is_final=False
            )
            
            # Step 4: Create retry schedule
            retry_schedule = self._create_retry_schedule(
                event_id=event_id,
                payment_link=payment_link,
                contact_info=contact_info,
                payment_event=payment_event
            )
            
            return {
                "success": True,
                "event_id": event_id,
                "payment_link": payment_link,
                "reminder_sent": reminder_result.get("success"),
                "retry_schedule": retry_schedule,
                "status": "initial_reminder_sent"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _create_retry_schedule(
        self,
        event_id: int,
        payment_link: str,
        contact_info: Dict[str, Any],
        payment_event: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Create retry schedule based on retry policy"""
        schedule = []
        
        for attempt in range(2, self.retry_policy["max_attempts"] + 1):
            schedule.append({
                "attempt": attempt,
                "scheduled_date": (
                    datetime.utcnow() + 
                    timedelta(days=(attempt - 1) * self.retry_policy["interval_days"])
                ).isoformat(),
                "is_final": attempt == self.retry_policy["max_attempts"]
            })
        
        return schedule
    
    def process_retry(
        self,
        event_id: int,
        attempt_number: int,
        payment_link: str,
        contact_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process a scheduled retry"""
        is_final = attempt_number >= self.retry_policy["max_attempts"]
        
        # Send reminder
        reminder_result = communication_tools.send_payment_reminder(
            contact_info=contact_info,
            payment_link=payment_link,
            attempt_number=attempt_number,
            is_final=is_final
        )
        
        # Update recovery attempts
        kpi_tools.update_recovery_status(
            event_id=event_id,
            resolved=False,
            recovery_attempts=attempt_number
        )
        
        return {
            "success": reminder_result.get("success"),
            "attempt_number": attempt_number,
            "is_final": is_final,
            "reminder_sent": reminder_result.get("success")
        }
    
    def escalate_unresolved(
        self,
        event_id: int,
        payment_event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Escalate unresolved payment to staff"""
        # Mark as escalated
        escalate_result = kpi_tools.escalate_to_staff(event_id)
        
        if not escalate_result.get("success"):
            return {"success": False, "error": "Failed to escalate"}
        
        # Create staff task (this would integrate with your task management system)
        staff_task = {
            "type": "payment_failure_escalation",
            "priority": "high",
            "member_id": payment_event["member_id"],
            "payment_id": payment_event["payment_id"],
            "amount": payment_event["amount"],
            "event_id": event_id,
            "created_at": datetime.utcnow().isoformat(),
            "status": "pending"
        }
        
        return {
            "success": True,
            "event_id": event_id,
            "staff_task": staff_task,
            "escalated_at": escalate_result.get("escalated_at")
        }
    
    def mark_payment_resolved(
        self,
        event_id: int,
        payment_id: str,
        provider: str
    ) -> Dict[str, Any]:
        """Mark payment as resolved when payment is completed"""
        # Verify payment status
        status_result = payment_tools.check_payment_status(payment_id, provider)
        
        if status_result.get("paid"):
            # Update recovery status
            update_result = kpi_tools.update_recovery_status(
                event_id=event_id,
                resolved=True
            )
            
            return {
                "success": True,
                "event_id": event_id,
                "resolved": True,
                "days_to_recover": update_result.get("days_to_recover")
            }
        else:
            return {
                "success": False,
                "error": "Payment not yet completed",
                "status": status_result.get("status")
            }
    
    def get_status_updates(
        self,
        member_id: str = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Get status updates for payment failures"""
        return kpi_tools.get_status_updates(member_id, limit)
    
    def get_kpi_report(
        self,
        start_date: str = None,
        end_date: str = None
    ) -> Dict[str, Any]:
        """Get comprehensive KPI report"""
        start = datetime.fromisoformat(start_date) if start_date else None
        end = datetime.fromisoformat(end_date) if end_date else None
        
        return {
            "recovery_percentage": kpi_tools.calculate_recovery_percentage(start, end),
            "avg_days_to_recover": kpi_tools.calculate_avg_days_to_recover(start, end),
            "involuntary_churn": kpi_tools.calculate_involuntary_churn(start, end)
        }


# Export agent instance
dunning_agent = DunningAgent()


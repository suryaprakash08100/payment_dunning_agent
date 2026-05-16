"""
Workflow Orchestrator for Dunning Agent

Handles the complete workflow:
1. Subscribe to payment_failed events
2. Create retry plan
3. Send pay link
4. Final notice
5. Staff escalation + status log
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dunning_agent import dunning_agent
from tools.kpi_tools import kpi_tools
from config import settings


class WorkflowOrchestrator:
    """Orchestrates the complete dunning workflow"""
    
    def __init__(self):
        self.agent = dunning_agent
        self.active_retries: Dict[int, Dict[str, Any]] = {}
    
    async def subscribe_to_payment_failed(
        self,
        payment_event: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Subscribe to payment_failed events
        
        This would typically be called by a webhook handler or event listener
        """
        print(f"[Workflow] Processing payment failure: {payment_event.get('payment_id')}")
        
        # Step 1: Handle payment failure (logs event, creates link, sends initial reminder)
        result = self.agent.handle_payment_failure(payment_event)
        
        if not result.get("success"):
            return result
        
        event_id = result["event_id"]
        payment_link = result["payment_link"]
        
        # Step 2: Schedule retries
        retry_schedule = result.get("retry_schedule", [])
        
        # Store retry information
        self.active_retries[event_id] = {
            "event_id": event_id,
            "payment_event": payment_event,
            "payment_link": payment_link,
            "retry_schedule": retry_schedule,
            "next_retry_index": 0,
            "created_at": datetime.utcnow()
        }
        
        # Schedule retries
        for retry_item in retry_schedule:
            scheduled_date = datetime.fromisoformat(retry_item["scheduled_date"])
            delay_seconds = (scheduled_date - datetime.utcnow()).total_seconds()
            
            if delay_seconds > 0:
                asyncio.create_task(
                    self._execute_retry_after_delay(
                        event_id,
                        retry_item["attempt"],
                        delay_seconds
                    )
                )
        
        return {
            "success": True,
            "event_id": event_id,
            "status": "initialized",
            "retry_schedule": retry_schedule,
            "message": "Payment failure processed, retries scheduled"
        }
    
    async def _execute_retry_after_delay(
        self,
        event_id: int,
        attempt_number: int,
        delay_seconds: float
    ):
        """Execute a retry after the specified delay"""
        await asyncio.sleep(delay_seconds)
        
        if event_id not in self.active_retries:
            print(f"[Workflow] Event {event_id} no longer active, skipping retry")
            return
        
        retry_info = self.active_retries[event_id]
        payment_event = retry_info["payment_event"]
        payment_link = retry_info["payment_link"]
        contact_info = payment_event.get("contact", {})
        contact_info["amount"] = payment_event["amount"]
        
        print(f"[Workflow] Executing retry {attempt_number} for event {event_id}")
        
        # Process retry
        result = self.agent.process_retry(
            event_id=event_id,
            attempt_number=attempt_number,
            payment_link=payment_link,
            contact_info=contact_info
        )
        
        if result.get("is_final"):
            # After final notice, wait before escalating
            await asyncio.sleep(settings.final_notice_days * 24 * 3600)
            
            # Check if still unresolved
            status = kpi_tools.get_status_updates(limit=1000)
            event = next(
                (e for e in status.get("events", []) if e["id"] == event_id),
                None
            )
            
            if event and not event.get("resolved"):
                print(f"[Workflow] Escalating unresolved payment {event_id}")
                escalate_result = self.agent.escalate_unresolved(
                    event_id=event_id,
                    payment_event=payment_event
                )
                print(f"[Workflow] Escalation result: {escalate_result}")
    
    def process_immediate_retry(
        self,
        event_id: int,
        attempt_number: int
    ) -> Dict[str, Any]:
        """Process an immediate retry (for testing or manual triggers)"""
        if event_id not in self.active_retries:
            return {"success": False, "error": "Event not found in active retries"}
        
        retry_info = self.active_retries[event_id]
        payment_event = retry_info["payment_event"]
        payment_link = retry_info["payment_link"]
        contact_info = payment_event.get("contact", {})
        contact_info["amount"] = payment_event["amount"]
        
        return self.agent.process_retry(
            event_id=event_id,
            attempt_number=attempt_number,
            payment_link=payment_link,
            contact_info=contact_info
        )
    
    def check_and_escalate_unresolved(self) -> List[Dict[str, Any]]:
        """Check for unresolved payments that need escalation"""
        escalated = []
        
        for event_id, retry_info in self.active_retries.items():
            # Check if all retries are complete and payment is still unresolved
            retry_schedule = retry_info.get("retry_schedule", [])
            if not retry_schedule:
                continue
            
            last_retry = max(retry_schedule, key=lambda x: x["attempt"])
            last_retry_date = datetime.fromisoformat(last_retry["scheduled_date"])
            
            # If final notice was sent and enough time has passed
            if last_retry.get("is_final"):
                time_since_final = datetime.utcnow() - last_retry_date
                if time_since_final.days >= settings.final_notice_days:
                    # Check if still unresolved
                    status = kpi_tools.get_status_updates(limit=1000)
                    event = next(
                        (e for e in status.get("events", []) if e["id"] == event_id),
                        None
                    )
                    
                    if event and not event.get("resolved") and not event.get("escalated"):
                        result = self.agent.escalate_unresolved(
                            event_id=event_id,
                            payment_event=retry_info["payment_event"]
                        )
                        if result.get("success"):
                            escalated.append(result)
        
        return escalated
    
    def get_workflow_status(self, event_id: int) -> Dict[str, Any]:
        """Get current workflow status for an event"""
        if event_id not in self.active_retries:
            return {"success": False, "error": "Event not found"}
        
        retry_info = self.active_retries[event_id]
        status = kpi_tools.get_status_updates(limit=1000)
        event = next(
            (e for e in status.get("events", []) if e["id"] == event_id),
            None
        )
        
        return {
            "success": True,
            "event_id": event_id,
            "retry_info": retry_info,
            "current_status": event,
            "next_retry": (
                retry_info["retry_schedule"][retry_info["next_retry_index"]]
                if retry_info["next_retry_index"] < len(retry_info["retry_schedule"])
                else None
            )
        }


# Export orchestrator instance
orchestrator = WorkflowOrchestrator()


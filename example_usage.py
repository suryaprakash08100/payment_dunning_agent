"""
Example usage of the Dunning Agent

This script demonstrates how to use the Payment Failure (Dunning) Agent
"""
import asyncio
from workflow_orchestrator import orchestrator
from dunning_agent import dunning_agent


async def example_payment_failure():
    """Example: Handle a payment failure event"""
    
    # Sample payment failure event
    payment_event = {
        "member_id": "member_12345",
        "payment_id": "pay_stripe_12345",
        "amount": 99.99,
        "currency": "USD",
        "provider": "stripe",  # or "square", "razorpay"
        "failure_reason": "insufficient_funds",
        "contact": {
            "email": "customer@example.com",
            "whatsapp_number": "+1234567890"  # Optional
        }
    }
    
    print("Processing payment failure event...")
    result = await orchestrator.subscribe_to_payment_failed(payment_event)
    
    print(f"\nResult: {result}")
    print(f"Event ID: {result.get('event_id')}")
    print(f"Payment Link: {result.get('payment_link')}")
    print(f"Retry Schedule: {result.get('retry_schedule')}")


async def example_check_status():
    """Example: Check status of payment failures"""
    
    # Get status updates
    status = dunning_agent.get_status_updates(limit=10)
    
    print("\nRecent Payment Failures:")
    for event in status.get("events", []):
        print(f"\nEvent ID: {event['id']}")
        print(f"Member: {event['member_id']}")
        print(f"Amount: ${event['amount']} {event['currency']}")
        print(f"Resolved: {event['resolved']}")
        print(f"Recovery Attempts: {event['recovery_attempts']}")
        print(f"Escalated: {event['escalated']}")


async def example_kpi_report():
    """Example: Get KPI report"""
    
    kpi_report = dunning_agent.get_kpi_report()
    
    print("\n=== KPI Report ===")
    print(f"Recovery Percentage: {kpi_report['recovery_percentage'].get('recovery_percentage', 0)}%")
    print(f"Average Days to Recover: {kpi_report['avg_days_to_recover'].get('avg_days_to_recover', 0)} days")
    print(f"Involuntary Churn Rate: {kpi_report['involuntary_churn'].get('churn_rate', 0)}%")


async def example_mark_resolved():
    """Example: Mark a payment as resolved"""
    
    # When a payment is completed, mark it as resolved
    result = dunning_agent.mark_payment_resolved(
        event_id=1,  # Replace with actual event ID
        payment_id="pay_stripe_12345",
        provider="stripe"
    )
    
    print(f"\nPayment Resolution: {result}")


if __name__ == "__main__":
    print("=== Dunning Agent Examples ===\n")
    
    # Run examples
    asyncio.run(example_payment_failure())
    asyncio.run(example_check_status())
    asyncio.run(example_kpi_report())


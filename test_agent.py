"""
Test script for Dunning Agent

This script tests the agent functionality without requiring all external services.
Useful for development and testing.
"""
import asyncio
from datetime import datetime
from workflow_orchestrator import orchestrator
from dunning_agent import dunning_agent
from tools.kpi_tools import kpi_tools


async def test_payment_failure_workflow():
    """Test the complete payment failure workflow"""
    print("=" * 60)
    print("Testing Payment Failure Workflow")
    print("=" * 60)
    
    # Create a test payment failure event
    test_event = {
        "member_id": "test_member_001",
        "payment_id": "test_pay_001",
        "amount": 99.99,
        "currency": "USD",
        "provider": "stripe",
        "failure_reason": "insufficient_funds",
        "contact": {
            "email": "test@example.com",
            "whatsapp_number": "+1234567890"
        }
    }
    
    print(f"\n1. Processing payment failure event...")
    print(f"   Member ID: {test_event['member_id']}")
    print(f"   Payment ID: {test_event['payment_id']}")
    print(f"   Amount: ${test_event['amount']} {test_event['currency']}")
    
    try:
        result = await orchestrator.subscribe_to_payment_failed(test_event)
        
        if result.get("success"):
            print(f"\n✓ Payment failure processed successfully!")
            print(f"   Event ID: {result.get('event_id')}")
            print(f"   Payment Link: {result.get('payment_link', 'N/A')}")
            print(f"   Reminder Sent: {result.get('reminder_sent', False)}")
            print(f"   Retry Schedule: {len(result.get('retry_schedule', []))} retries scheduled")
            
            event_id = result.get('event_id')
            
            # Test status query
            print(f"\n2. Checking status...")
            status = dunning_agent.get_status_updates(limit=5)
            if status.get("success"):
                print(f"   ✓ Found {len(status.get('events', []))} events")
            
            # Test KPI metrics
            print(f"\n3. Checking KPI metrics...")
            kpi = dunning_agent.get_kpi_report()
            print(f"   Recovery %: {kpi['recovery_percentage'].get('recovery_percentage', 0)}%")
            print(f"   Avg Days to Recover: {kpi['avg_days_to_recover'].get('avg_days_to_recover', 0)}")
            print(f"   Involuntary Churn: {kpi['involuntary_churn'].get('churn_rate', 0)}%")
            
            # Test marking as resolved
            print(f"\n4. Testing payment resolution...")
            # Note: This will fail if payment isn't actually paid, but tests the flow
            resolve_result = dunning_agent.mark_payment_resolved(
                event_id=event_id,
                payment_id=test_event['payment_id'],
                provider=test_event['provider']
            )
            print(f"   Result: {resolve_result.get('success', False)}")
            if not resolve_result.get('success'):
                print(f"   (Expected - payment not actually completed)")
            
            return True
        else:
            print(f"\n✗ Failed to process payment failure")
            print(f"   Error: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"\n✗ Error during test: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_tools():
    """Test individual tools"""
    print("\n" + "=" * 60)
    print("Testing Individual Tools")
    print("=" * 60)
    
    # Test KPI tools
    print("\n1. Testing KPI Tools...")
    try:
        result = kpi_tools.log_payment_failure(
            member_id="test_member_tool",
            payment_id="test_pay_tool",
            amount=50.00,
            currency="USD",
            provider="stripe",
            failure_reason="test"
        )
        if result.get("success"):
            print(f"   ✓ KPI logging works (Event ID: {result.get('event_id')})")
        else:
            print(f"   ✗ KPI logging failed: {result.get('error')}")
    except Exception as e:
        print(f"   ✗ KPI tools error: {e}")
    
    # Test recovery percentage calculation
    try:
        recovery = kpi_tools.calculate_recovery_percentage()
        print(f"   ✓ Recovery calculation works: {recovery.get('recovery_percentage', 0)}%")
    except Exception as e:
        print(f"   ✗ Recovery calculation error: {e}")


async def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("Dunning Agent Test Suite")
    print("=" * 60)
    
    # Test tools first
    test_tools()
    
    # Test workflow
    workflow_success = await test_payment_failure_workflow()
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    if workflow_success:
        print("✓ Core workflow test passed")
    else:
        print("✗ Core workflow test failed")
    
    print("\nNote: Some tests may show expected failures if external services")
    print("(payment processors, communication channels) are not configured.")
    print("This is normal for local testing.")


if __name__ == "__main__":
    asyncio.run(main())


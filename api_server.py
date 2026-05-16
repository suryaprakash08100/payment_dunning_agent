"""
FastAPI server for Dunning Agent

Provides REST API endpoints for:
- Webhook to receive payment_failed events
- Manual triggers for retries
- Status queries
- KPI reports
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from workflow_orchestrator import orchestrator
from dunning_agent import dunning_agent
import asyncio

app = FastAPI(title="Dunning Agent API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class PaymentFailureEvent(BaseModel):
    member_id: str
    payment_id: str
    amount: float
    currency: str = "USD"
    provider: str  # stripe, square, razorpay
    failure_reason: Optional[str] = None
    contact: Dict[str, Any]  # {email, whatsapp_number}


class RetryRequest(BaseModel):
    event_id: int
    attempt_number: int


class StatusQuery(BaseModel):
    member_id: Optional[str] = None
    limit: int = 10


class KPIQuery(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None


# API Endpoints
@app.post("/webhook/payment-failed")
async def handle_payment_failed(event: PaymentFailureEvent):
    """
    Webhook endpoint to receive payment_failed events
    
    This is the main entry point for the dunning workflow
    """
    try:
        result = await orchestrator.subscribe_to_payment_failed(event.dict())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/retry/process")
async def process_retry(request: RetryRequest):
    """Manually trigger a retry for a payment failure"""
    try:
        result = orchestrator.process_immediate_retry(
            request.event_id,
            request.attempt_number
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/payment/resolved")
async def mark_payment_resolved(
    event_id: int,
    payment_id: str,
    provider: str
):
    """Mark a payment as resolved"""
    try:
        result = dunning_agent.mark_payment_resolved(
            event_id, payment_id, provider
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status/{event_id}")
async def get_workflow_status(event_id: int):
    """Get workflow status for a specific event"""
    try:
        result = orchestrator.get_workflow_status(event_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/status/query")
async def query_status(query: StatusQuery):
    """Query status updates for payment failures"""
    try:
        result = dunning_agent.get_status_updates(
            query.member_id,
            query.limit
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/kpi/report")
async def get_kpi_report(query: KPIQuery):
    """Get KPI report"""
    try:
        result = dunning_agent.get_kpi_report(
            query.start_date,
            query.end_date
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/escalate/check")
async def check_and_escalate():
    """Check for unresolved payments and escalate if needed"""
    try:
        result = orchestrator.check_and_escalate_unresolved()
        return {
            "success": True,
            "escalated_count": len(result),
            "escalated": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "dunning-agent"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


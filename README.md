# Payment Failure (Dunning) Agent

A smart payment recovery agent built with the Agno AI framework that handles payment failures with intelligent retries, alternative payment links, and staff escalation.

## Features

- **Smart Retries**: Automated retry logic based on configurable policies
- **Multi-Provider Support**: Stripe, Square, and Razorpay integration
- **Multi-Channel Communication**: WhatsApp and Email notifications
- **KPI Tracking**: Recovery percentage, days-to-recover, involuntary churn metrics
- **Staff Escalation**: Automatic escalation for unresolved payments
- **Production-Ready API**: FastAPI-based REST API with webhook support

## Architecture

```
┌─────────────────┐
│ Payment Failed  │
│    Event        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Dunning Agent  │
│  (Agno Agent)   │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌──────────┐
│ Payment│ │Communication│
│ Tools  │ │   Tools   │
└────────┘ └──────────┘
    │         │
    └────┬────┘
         │
         ▼
┌─────────────────┐
│  KPI Tracking   │
│     Tools       │
└─────────────────┘
```

## Installation

1. **Clone the repository** (or create the project structure)

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Install Agno Framework**:
```bash
# Agno can be installed via pip or from source
pip install agno
# Or follow Agno's official installation guide:
# https://docs.agno.com/getting-started/installation
```

4. **Set up environment variables**:
Create a `.env` file in the project root with your configuration:
```bash
# Copy the example and edit with your values
# See .env.example for all required variables
```

5. **Verify setup**:
```bash
python setup_verification.py
```

6. **Initialize the database**:
The database will be automatically created on first run.

## Configuration

Edit `.env` file with your credentials:

### Required Configuration

- **Agno**: API key, model provider, model name
- **Payment Processors**: At least one of Stripe, Square, or Razorpay
- **Communication**: Twilio (for WhatsApp) and/or SendGrid (for Email)

### Retry Policy

- `MAX_RETRY_ATTEMPTS`: Maximum retry attempts (default: 3)
- `RETRY_INTERVAL_DAYS`: Days between retries (default: 2)
- `FINAL_NOTICE_DAYS`: Days to wait after final notice before escalation (default: 7)

## Usage

### Start the API Server

```bash
python api_server.py
```

The API will be available at `http://localhost:8000`

### Webhook Integration

Subscribe to payment failure events by sending POST requests to `/webhook/payment-failed`:

```python
import requests

event = {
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

response = requests.post(
    "http://localhost:8000/webhook/payment-failed",
    json=event
)
```

### Workflow

1. **Payment Failure Event** → Agent receives event via webhook
2. **Log Event** → Payment failure is logged for KPI tracking
3. **Create Payment Link** → Alternative payment link generated
4. **Send Initial Reminder** → First reminder sent via WhatsApp/Email
5. **Schedule Retries** → Retries scheduled based on policy
6. **Final Notice** → Final notice sent after max attempts
7. **Staff Escalation** → Unresolved payments escalated to staff

### API Endpoints

- `POST /webhook/payment-failed` - Receive payment failure events
- `POST /retry/process` - Manually trigger a retry
- `POST /payment/resolved` - Mark payment as resolved
- `GET /status/{event_id}` - Get workflow status
- `POST /status/query` - Query status updates
- `POST /kpi/report` - Get KPI metrics
- `POST /escalate/check` - Check and escalate unresolved payments
- `GET /health` - Health check

## KPI Metrics

The agent tracks three key metrics:

1. **Recovery Percentage**: % of failed payments that were recovered
2. **Days to Recover**: Average days to recover a failed payment
3. **Involuntary Churn**: % of escalated payments that remain unresolved

Query KPIs:
```python
response = requests.post(
    "http://localhost:8000/kpi/report",
    json={
        "start_date": "2024-01-01T00:00:00",
        "end_date": "2024-12-31T23:59:59"
    }
)
```

## Integrations

### Tier-0: Communication
- **WhatsApp**: Via Twilio API
- **Email**: Via SendGrid API

### Tier-1: Payment Processors
- **Stripe**: Full checkout session support
- **Square**: Payment link generation
- **Razorpay**: Payment link with reminders

### Tier-2: Accounting Sync
- Database logging for accounting system integration
- Event tracking for reconciliation

## Development

### Project Structure

```
.
├── dunning_agent.py          # Main agent implementation
├── workflow_orchestrator.py  # Workflow orchestration
├── api_server.py             # FastAPI REST API
├── config.py                 # Configuration management
├── tools/
│   ├── payment_tools.py      # Payment processor integrations
│   ├── communication_tools.py # WhatsApp/Email tools
│   └── kpi_tools.py          # KPI tracking and analytics
├── requirements.txt          # Python dependencies
├── .env.example             # Environment variables template
└── README.md                # This file
```

### Testing

Test the agent with a sample payment failure:

```python
from workflow_orchestrator import orchestrator
import asyncio

event = {
    "member_id": "test_member_001",
    "payment_id": "test_pay_001",
    "amount": 49.99,
    "currency": "USD",
    "provider": "stripe",
    "failure_reason": "card_declined",
    "contact": {
        "email": "test@example.com",
        "whatsapp_number": "+1234567890"
    }
}

result = asyncio.run(orchestrator.subscribe_to_payment_failed(event))
print(result)
```

## ROI Benefits

- **Reduces Involuntary Churn**: Automated recovery process prevents customer loss
- **Improves Collections**: Systematic retry approach increases payment recovery
- **Staff Efficiency**: Only escalates truly unresolved cases
- **Data-Driven**: KPI tracking enables optimization

## License

MIT License

## Setup Verification

Run the setup verification script to check your installation:

```bash
python setup_verification.py
```

This will verify:
- All required packages are installed
- Configuration is properly set up
- Database can be initialized

## Support

For issues and questions, please refer to the Agno framework documentation:
- [Agno Documentation](https://docs.agno.com)
- [Agno GitHub](https://github.com/agno-agi/agno)

**Note**: The exact Agno API structure may vary by version. If you encounter import errors, please check the Agno documentation for the correct import paths for your version.


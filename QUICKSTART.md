# Quick Start Guide

Get your Dunning Agent up and running in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Configure Environment

Create a `.env` file in the project root:

```env
# Minimum required configuration
AGNO_API_KEY=your_agno_api_key
AGNO_MODEL_PROVIDER=openai
AGNO_MODEL_NAME=gpt-4

# At least one payment processor
STRIPE_API_KEY=sk_test_your_key

# At least one communication channel
SENDGRID_API_KEY=your_sendgrid_key
FROM_EMAIL=noreply@yourcompany.com
```

## Step 3: Verify Setup

```bash
python setup_verification.py
```

## Step 4: Start the API Server

```bash
python api_server.py
```

The API will be available at `http://localhost:8000`

## Step 5: Test with a Payment Failure Event

```python
import requests

# Send a test payment failure event
event = {
    "member_id": "test_member_001",
    "payment_id": "pay_test_001",
    "amount": 49.99,
    "currency": "USD",
    "provider": "stripe",
    "failure_reason": "card_declined",
    "contact": {
        "email": "test@example.com"
    }
}

response = requests.post(
    "http://localhost:8000/webhook/payment-failed",
    json=event
)

print(response.json())
```

## What Happens Next?

1. ✅ Payment failure is logged
2. ✅ Payment link is created
3. ✅ Initial reminder is sent
4. ✅ Retries are scheduled automatically
5. ✅ Final notice sent after max attempts
6. ✅ Unresolved payments escalated to staff

## Check Status

```python
# Get status updates
response = requests.post(
    "http://localhost:8000/status/query",
    json={"limit": 10}
)
print(response.json())

# Get KPI report
response = requests.post(
    "http://localhost:8000/kpi/report"
)
print(response.json())
```

## Next Steps

- Integrate with your payment processor webhooks
- Customize retry policy in `.env`
- Set up staff escalation integration
- Monitor KPIs via the API

For more details, see the [README.md](README.md).


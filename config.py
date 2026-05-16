"""Configuration settings for Dunning Agent"""
import os
from dotenv import load_dotenv

# Try to import pydantic_settings, fallback to pydantic if not available
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    """Application settings"""
    
    # Agno Configuration
    agno_api_key: str = os.getenv("AGNO_API_KEY", "")
    agno_model_provider: str = os.getenv("AGNO_MODEL_PROVIDER", "openai")
    agno_model_name: str = os.getenv("AGNO_MODEL_NAME", "gpt-4")
    
    # Payment Processors
    stripe_api_key: str = os.getenv("STRIPE_API_KEY", "")
    square_application_id: str = os.getenv("SQUARE_APPLICATION_ID", "")
    square_access_token: str = os.getenv("SQUARE_ACCESS_TOKEN", "")
    razorpay_key_id: str = os.getenv("RAZORPAY_KEY_ID", "")
    razorpay_key_secret: str = os.getenv("RAZORPAY_KEY_SECRET", "")
    
    # Communication
    twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    twilio_whatsapp_number: str = os.getenv("TWILIO_WHATSAPP_NUMBER", "")
    sendgrid_api_key: str = os.getenv("SENDGRID_API_KEY", "")
    from_email: str = os.getenv("FROM_EMAIL", "noreply@yourcompany.com")
    
    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./dunning_agent.db")
    
    # Retry Policy
    max_retry_attempts: int = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
    retry_interval_days: int = int(os.getenv("RETRY_INTERVAL_DAYS", "2"))
    final_notice_days: int = int(os.getenv("FINAL_NOTICE_DAYS", "7"))
    
    class Config:
        env_file = ".env"


settings = Settings()


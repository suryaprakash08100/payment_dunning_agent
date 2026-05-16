"""KPI tracking and analytics tools"""
from datetime import datetime, timedelta
from typing import Dict, Any, List
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import settings

Base = declarative_base()


class PaymentFailureEvent(Base):
    """Database model for payment failure events"""
    __tablename__ = "payment_failures"
    
    id = Column(Integer, primary_key=True)
    member_id = Column(String, nullable=False)
    payment_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    provider = Column(String, nullable=False)  # stripe, square, razorpay
    failure_reason = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    days_to_recover = Column(Integer, nullable=True)
    recovery_attempts = Column(Integer, default=0)
    escalated = Column(Boolean, default=False)
    escalated_at = Column(DateTime, nullable=True)


class KPITools:
    """Tools for tracking KPIs: recovery %, days-to-recover, involuntary churn"""
    
    def __init__(self):
        self.engine = create_engine(settings.database_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
    
    def log_payment_failure(
        self,
        member_id: str,
        payment_id: str,
        amount: float,
        currency: str,
        provider: str,
        failure_reason: str = None
    ) -> Dict[str, Any]:
        """Log a payment failure event"""
        session = self.Session()
        try:
            event = PaymentFailureEvent(
                member_id=member_id,
                payment_id=payment_id,
                amount=amount,
                currency=currency,
                provider=provider,
                failure_reason=failure_reason
            )
            session.add(event)
            session.commit()
            
            return {
                "success": True,
                "event_id": event.id,
                "created_at": event.created_at.isoformat()
            }
        except Exception as e:
            session.rollback()
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def update_recovery_status(
        self,
        event_id: int,
        resolved: bool = True,
        recovery_attempts: int = None
    ) -> Dict[str, Any]:
        """Update recovery status for a payment failure"""
        session = self.Session()
        try:
            event = session.query(PaymentFailureEvent).filter_by(id=event_id).first()
            if not event:
                return {"success": False, "error": "Event not found"}
            
            event.resolved = resolved
            if resolved:
                event.resolved_at = datetime.utcnow()
                if event.created_at:
                    delta = event.resolved_at - event.created_at
                    event.days_to_recover = delta.days
            
            if recovery_attempts is not None:
                event.recovery_attempts = recovery_attempts
            
            session.commit()
            
            return {
                "success": True,
                "event_id": event.id,
                "resolved": event.resolved,
                "days_to_recover": event.days_to_recover
            }
        except Exception as e:
            session.rollback()
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def escalate_to_staff(
        self,
        event_id: int
    ) -> Dict[str, Any]:
        """Mark event as escalated to staff"""
        session = self.Session()
        try:
            event = session.query(PaymentFailureEvent).filter_by(id=event_id).first()
            if not event:
                return {"success": False, "error": "Event not found"}
            
            event.escalated = True
            event.escalated_at = datetime.utcnow()
            session.commit()
            
            return {
                "success": True,
                "event_id": event.id,
                "escalated_at": event.escalated_at.isoformat()
            }
        except Exception as e:
            session.rollback()
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def calculate_recovery_percentage(
        self,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> Dict[str, Any]:
        """Calculate recovery percentage"""
        session = self.Session()
        try:
            query = session.query(PaymentFailureEvent)
            
            if start_date:
                query = query.filter(PaymentFailureEvent.created_at >= start_date)
            if end_date:
                query = query.filter(PaymentFailureEvent.created_at <= end_date)
            
            total_failures = query.count()
            resolved_failures = query.filter_by(resolved=True).count()
            
            recovery_percentage = (resolved_failures / total_failures * 100) if total_failures > 0 else 0
            
            return {
                "success": True,
                "total_failures": total_failures,
                "resolved_failures": resolved_failures,
                "recovery_percentage": round(recovery_percentage, 2)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def calculate_avg_days_to_recover(
        self,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> Dict[str, Any]:
        """Calculate average days to recover"""
        session = self.Session()
        try:
            query = session.query(PaymentFailureEvent).filter_by(resolved=True)
            
            if start_date:
                query = query.filter(PaymentFailureEvent.created_at >= start_date)
            if end_date:
                query = query.filter(PaymentFailureEvent.created_at <= end_date)
            
            events = query.all()
            if not events:
                return {
                    "success": True,
                    "avg_days_to_recover": 0,
                    "count": 0
                }
            
            days_list = [e.days_to_recover for e in events if e.days_to_recover is not None]
            avg_days = sum(days_list) / len(days_list) if days_list else 0
            
            return {
                "success": True,
                "avg_days_to_recover": round(avg_days, 2),
                "count": len(days_list)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def calculate_involuntary_churn(
        self,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> Dict[str, Any]:
        """Calculate involuntary churn (unresolved after escalation)"""
        session = self.Session()
        try:
            query = session.query(PaymentFailureEvent).filter_by(escalated=True, resolved=False)
            
            if start_date:
                query = query.filter(PaymentFailureEvent.created_at >= start_date)
            if end_date:
                query = query.filter(PaymentFailureEvent.created_at <= end_date)
            
            churned_count = query.count()
            total_escalated = session.query(PaymentFailureEvent).filter_by(escalated=True).count()
            
            churn_rate = (churned_count / total_escalated * 100) if total_escalated > 0 else 0
            
            return {
                "success": True,
                "involuntary_churn_count": churned_count,
                "total_escalated": total_escalated,
                "churn_rate": round(churn_rate, 2)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def get_status_updates(
        self,
        member_id: str = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Get status updates for payment failures"""
        session = self.Session()
        try:
            query = session.query(PaymentFailureEvent)
            
            if member_id:
                query = query.filter_by(member_id=member_id)
            
            events = query.order_by(PaymentFailureEvent.created_at.desc()).limit(limit).all()
            
            return {
                "success": True,
                "events": [
                    {
                        "id": e.id,
                        "member_id": e.member_id,
                        "amount": e.amount,
                        "currency": e.currency,
                        "provider": e.provider,
                        "resolved": e.resolved,
                        "recovery_attempts": e.recovery_attempts,
                        "escalated": e.escalated,
                        "created_at": e.created_at.isoformat() if e.created_at else None,
                        "resolved_at": e.resolved_at.isoformat() if e.resolved_at else None,
                        "days_to_recover": e.days_to_recover
                    }
                    for e in events
                ]
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            session.close()


# Export tools for Agno
kpi_tools = KPITools()


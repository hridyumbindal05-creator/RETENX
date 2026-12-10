"""
RETENX Relational Database Schema (17 Normalized Tables).

Supports PostgreSQL and SQLite fallback via SQLAlchemy 2.0 ORM.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="analyst", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    scenarios: Mapped[list["BusinessScenario"]] = relationship(back_populates="owner")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")


class CustomerSegment(Base):
    __tablename__ = "customer_segments"

    segment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    segment_name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    value_tier: Mapped[str] = mapped_column(String(30), nullable=False)
    min_score: Mapped[float] = mapped_column(Float, default=0.0)
    max_score: Mapped[float] = mapped_column(Float, default=100.0)

    customers: Mapped[list["Customer"]] = relationship(back_populates="segment")


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("customer_segments.segment_id"), nullable=True, index=True)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    age_group: Mapped[int] = mapped_column(Integer, nullable=False)
    tariff_plan: Mapped[int] = mapped_column(Integer, nullable=False)
    tariff_plan_label: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False)
    status_label: Mapped[str] = mapped_column(String(40), nullable=False)
    subscription_length: Mapped[int] = mapped_column(Integer, nullable=False)
    tenure_bucket: Mapped[str] = mapped_column(String(20), nullable=False)
    charge_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    call_failure: Mapped[int] = mapped_column(Integer, nullable=False)
    complains: Mapped[int] = mapped_column(Integer, nullable=False)
    seconds_of_use: Mapped[int] = mapped_column(Integer, nullable=False)
    frequency_of_use: Mapped[int] = mapped_column(Integer, nullable=False)
    frequency_of_sms: Mapped[int] = mapped_column(Integer, nullable=False)
    distinct_called_numbers: Mapped[int] = mapped_column(Integer, nullable=False)
    customer_value: Mapped[float] = mapped_column(Float, nullable=False)
    value_tier: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    engagement_score: Mapped[float] = mapped_column(Float, nullable=False)
    avg_call_duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    call_failure_rate: Mapped[float] = mapped_column(Float, default=0.0)
    churn_actual: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    data_source: Mapped[str] = mapped_column(String(40), default="UCI_IRANIAN_CHURN", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    segment: Mapped["CustomerSegment | None"] = relationship(back_populates="customers")
    subscriptions: Mapped[list["Subscription"]] = relationship(back_populates="customer")
    predictions: Mapped[list["ChurnPrediction"]] = relationship(back_populates="customer")

    __table_args__ = (
        CheckConstraint("churn_actual IN (0, 1)", name="ck_customers_churn_binary"),
        Index("ix_customers_value_churn", "value_tier", "churn_actual"),
    )


class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    plan_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(30), nullable=False)
    monthly_fee: Mapped[float] = mapped_column(Float, nullable=False)
    tier: Mapped[str] = mapped_column(String(30), nullable=False)

    subscriptions: Mapped[list["Subscription"]] = relationship(back_populates="plan")


class Subscription(Base):
    __tablename__ = "subscriptions"

    subscription_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("subscription_plans.plan_id"), nullable=False, index=True)
    start_date: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    monthly_recurring_revenue: Mapped[float] = mapped_column(Float, nullable=False)
    auto_renew: Mapped[int] = mapped_column(Integer, default=1)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="subscriptions")
    plan: Mapped["SubscriptionPlan"] = relationship(back_populates="subscriptions")


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    subscription_id: Mapped[str] = mapped_column(ForeignKey("subscriptions.subscription_id"), nullable=False, index=True)
    transaction_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    transaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    channel: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)

    __table_args__ = (
        Index("ix_transactions_cust_date", "customer_id", "transaction_date"),
    )


class Payment(Base):
    __tablename__ = "payments"

    payment_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.transaction_id"), nullable=False, index=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    payment_date: Mapped[str] = mapped_column(String(20), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(30), nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)


class CustomerInteraction(Base):
    __tablename__ = "customer_interactions"

    interaction_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    interaction_date: Mapped[str] = mapped_column(String(20), nullable=False)
    interaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    ticket_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    created_date: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    resolution_hours: Mapped[float] = mapped_column(Float, nullable=False)
    satisfaction_score: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    model_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    precision: Mapped[float] = mapped_column(Float, nullable=False)
    recall: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    roc_auc: Mapped[float] = mapped_column(Float, nullable=False)
    pr_auc: Mapped[float] = mapped_column(Float, nullable=False)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ChurnPrediction(Base):
    __tablename__ = "churn_predictions"

    prediction_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    model_id: Mapped[int | None] = mapped_column(ForeignKey("model_versions.model_id"), nullable=True)
    churn_probability: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    expected_revenue_at_risk: Mapped[float] = mapped_column(Float, nullable=False)
    top_risk_factor: Mapped[str] = mapped_column(String(120), nullable=False)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    customer: Mapped["Customer"] = relationship(back_populates="predictions")


class RetentionCampaign(Base):
    __tablename__ = "retention_campaigns"

    campaign_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    campaign_name: Mapped[str] = mapped_column(String(120), nullable=False)
    strategy_type: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[str] = mapped_column(String(20), nullable=False)
    end_date: Mapped[str] = mapped_column(String(20), nullable=False)
    budget: Mapped[float] = mapped_column(Float, nullable=False)
    cost_per_customer: Mapped[float] = mapped_column(Float, nullable=False)
    discount_pct: Mapped[float] = mapped_column(Float, nullable=False)
    target_segment: Mapped[str] = mapped_column(String(80), nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)


class CampaignResult(Base):
    __tablename__ = "campaign_results"

    result_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("retention_campaigns.campaign_id"), nullable=False, index=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), nullable=False, index=True)
    offer_cost: Mapped[float] = mapped_column(Float, nullable=False)
    responded: Mapped[int] = mapped_column(Integer, nullable=False)
    retained: Mapped[int] = mapped_column(Integer, nullable=False)
    simulated_revenue_saved: Mapped[float] = mapped_column(Float, nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="SYNTHETIC_DEMO", nullable=False)


class RevenueForecast(Base):
    __tablename__ = "revenue_forecasts"

    forecast_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    forecast_month: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    baseline_mrr: Mapped[float] = mapped_column(Float, nullable=False)
    projected_mrr_no_action: Mapped[float] = mapped_column(Float, nullable=False)
    projected_mrr_with_retention: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_low: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_high: Mapped[float] = mapped_column(Float, nullable=False)
    model_method: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class BusinessScenario(Base):
    __tablename__ = "business_scenarios"

    scenario_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    scenario_name: Mapped[str] = mapped_column(String(120), nullable=False)
    strategy_type: Mapped[str] = mapped_column(String(40), nullable=False)
    budget: Mapped[float] = mapped_column(Float, nullable=False)
    targeting_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    cost_per_customer: Mapped[float] = mapped_column(Float, nullable=False)
    assumed_success_rate: Mapped[float] = mapped_column(Float, nullable=False)
    discount_pct: Mapped[float] = mapped_column(Float, nullable=False)
    expected_revenue_recovered: Mapped[float] = mapped_column(Float, nullable=False)
    expected_roi_pct: Mapped[float] = mapped_column(Float, nullable=False)
    customers_targeted: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    owner: Mapped["User | None"] = relationship(back_populates="scenarios")


class Recommendation(Base):
    __tablename__ = "recommendations"

    recommendation_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_impact: Mapped[str] = mapped_column(String(120), nullable=False)
    data_grounding: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    log_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User | None"] = relationship(back_populates="audit_logs")

"""Business Analytics Endpoints: Executive Overview, Customer 360, Revenue, Churn, Campaigns."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.tables import (
    CampaignResult,
    ChurnPrediction,
    Customer,
    Recommendation,
    RetentionCampaign,
    RevenueForecast,
    Subscription,
    SupportTicket,
    Transaction,
    User,
)
from machine_learning.predictor import ChurnPredictorService

router = APIRouter(prefix="/api/analytics", tags=["Business Analytics"])
_predictor = ChurnPredictorService()


def _cust_scope(query, user: User):
    return query.filter(or_(Customer.owner_user_id == None, Customer.owner_user_id == user.id))  # noqa: E711


@router.get("/overview")
def get_executive_overview(
    value_tier: Optional[str] = Query(None),
    tariff_plan: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = _cust_scope(db.query(Customer), current_user)
    if value_tier and value_tier != "All":
        q = q.filter(Customer.value_tier == value_tier)
    if tariff_plan in (1, 2):
        q = q.filter(Customer.tariff_plan == tariff_plan)

    customers = q.all()
    cust_ids = {c.customer_id for c in customers}
    total = len(customers)
    churned = sum(c.churn_actual for c in customers)
    active = total - churned
    churn_rate = round((churned / max(total, 1)) * 100, 2)
    retention_rate = round(100.0 - churn_rate, 2)

    subs = db.query(Subscription).filter(Subscription.customer_id.in_(cust_ids)).all() if cust_ids else []
    active_mrr = round(sum(s.monthly_recurring_revenue for s in subs if s.status == "Active"), 2)
    total_mrr = round(sum(s.monthly_recurring_revenue for s in subs), 2)
    arpu = round(total_mrr / max(total, 1), 2)
    avg_tenure = round(sum(c.subscription_length for c in customers) / max(total, 1), 1)
    clv = round(arpu * avg_tenure, 2)

    preds = db.query(ChurnPrediction).filter(ChurnPrediction.customer_id.in_(cust_ids)).all() if cust_ids else []
    high_risk = sum(1 for p in preds if p.risk_tier in ("High", "Critical"))
    rev_at_risk = round(sum(p.expected_revenue_at_risk for p in preds), 2)
    # Estimated retention opportunity at 35% assumed campaign effectiveness (explicitly labeled)
    est_opportunity = round(rev_at_risk * 0.35, 2)

    recs = db.query(Recommendation).order_by(Recommendation.recommendation_id.asc()).limit(5).all()

    return {
        "kpis": {
            "total_customers": total,
            "active_customers": active,
            "churned_customers": churned,
            "churn_rate_pct": churn_rate,
            "retention_rate_pct": retention_rate,
            "monthly_recurring_revenue": active_mrr,
            "arpu": arpu,
            "estimated_clv": clv,
            "expected_revenue_at_risk": rev_at_risk,
            "high_risk_customers": high_risk,
            "estimated_retention_opportunity": est_opportunity,
        },
        "data_labels": {
            "customer_metrics": "UCI_IRANIAN_CHURN",
            "revenue_metrics": "SYNTHETIC_DEMO",
            "retention_opportunity_note": "Assumes 35% intervention effectiveness (simulated)",
        },
        "recommendations": [
            {
                "id": r.recommendation_id,
                "category": r.category,
                "priority": r.priority,
                "title": r.title,
                "rationale": r.rationale,
                "estimated_impact": r.estimated_impact,
                "data_grounding": r.data_grounding,
            }
            for r in recs
        ],
    }


@router.get("/customers")
def get_customer_intelligence(
    search: str = Query("", max_length=60),
    value_tier: Optional[str] = Query(None),
    risk_tier: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=5, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(Customer, Subscription, ChurnPrediction)
        .outerjoin(Subscription, Customer.customer_id == Subscription.customer_id)
        .outerjoin(ChurnPrediction, Customer.customer_id == ChurnPrediction.customer_id)
        .filter(or_(Customer.owner_user_id == None, Customer.owner_user_id == current_user.id))  # noqa: E711
    )
    if search:
        q = q.filter(Customer.customer_id.ilike(f"%{search}%"))
    if value_tier and value_tier != "All":
        q = q.filter(Customer.value_tier == value_tier)
    if risk_tier and risk_tier != "All":
        q = q.filter(ChurnPrediction.risk_tier == risk_tier)

    total = q.count()
    rows = (
        q.order_by(ChurnPrediction.expected_revenue_at_risk.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        {
            "customer_id": c.customer_id,
            "age": c.age,
            "value_tier": c.value_tier,
            "tariff_plan": c.tariff_plan_label,
            "status": c.status_label,
            "subscription_length": c.subscription_length,
            "tenure_bucket": c.tenure_bucket,
            "complains": c.complains,
            "customer_value": c.customer_value,
            "engagement_score": c.engagement_score,
            "mrr": round(s.monthly_recurring_revenue, 2) if s else 0.0,
            "churn_actual": c.churn_actual,
            "churn_probability": round(p.churn_probability, 4) if p else 0.0,
            "risk_tier": p.risk_tier if p else "Unknown",
            "expected_revenue_at_risk": round(p.expected_revenue_at_risk, 2) if p else 0.0,
            "top_risk_factor": p.top_risk_factor if p else "N/A",
        }
        for c, s, p in rows
    ]

    # Segment & Cohort summaries
    seg_summary = db.execute(text("""
        SELECT c.value_tier, COUNT(*) AS cnt, ROUND(AVG(c.customer_value), 2) AS avg_val,
               ROUND(AVG(c.engagement_score), 2) AS avg_eng,
               ROUND(AVG(c.churn_actual)*100, 2) AS churn_pct
        FROM customers c
        GROUP BY c.value_tier
    """)).mappings().all()

    cohort_summary = db.execute(text("""
        SELECT c.tenure_bucket, COUNT(*) AS cnt,
               ROUND(AVG(1 - c.churn_actual)*100, 2) AS retention_pct,
               ROUND(AVG(c.engagement_score), 2) AS avg_eng
        FROM customers c
        GROUP BY c.tenure_bucket
    """)).mappings().all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
        "segment_summary": [dict(r) for r in seg_summary],
        "cohort_summary": [dict(r) for r in cohort_summary],
    }


@router.get("/customer/{customer_id}")
def get_customer_detail(
    customer_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Customer).filter(
        Customer.customer_id == customer_id,
        or_(Customer.owner_user_id == None, Customer.owner_user_id == current_user.id),  # noqa: E711
    ).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    sub = db.query(Subscription).filter(Subscription.customer_id == customer_id).first()
    tickets = db.query(SupportTicket).filter(SupportTicket.customer_id == customer_id).limit(10).all()

    explanation = _predictor.predict_single({
        "call_failure": c.call_failure,
        "complains": c.complains,
        "subscription_length": c.subscription_length,
        "charge_amount": c.charge_amount,
        "seconds_of_use": c.seconds_of_use,
        "frequency_of_use": c.frequency_of_use,
        "frequency_of_sms": c.frequency_of_sms,
        "distinct_called_numbers": c.distinct_called_numbers,
        "age_group": c.age_group,
        "tariff_plan": c.tariff_plan,
        "status": c.status,
        "age": c.age,
        "customer_value": c.customer_value,
    })

    return {
        "customer": {
            "customer_id": c.customer_id,
            "age": c.age,
            "value_tier": c.value_tier,
            "tariff_plan": c.tariff_plan_label,
            "status": c.status_label,
            "subscription_length": c.subscription_length,
            "complains": c.complains,
            "seconds_of_use": c.seconds_of_use,
            "frequency_of_use": c.frequency_of_use,
            "call_failure": c.call_failure,
            "customer_value": c.customer_value,
            "engagement_score": c.engagement_score,
            "mrr": round(sub.monthly_recurring_revenue, 2) if sub else 0.0,
        },
        "explanation": explanation,
        "recent_tickets": [
            {
                "ticket_id": t.ticket_id,
                "created_date": t.created_date,
                "category": t.category,
                "priority": t.priority,
                "status": t.status,
            }
            for t in tickets
        ],
    }


@router.get("/revenue")
def get_revenue_intelligence(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    monthly_rows = db.execute(text("""
        SELECT SUBSTR(transaction_date, 1, 7) AS year_month,
               ROUND(SUM(amount), 2) AS revenue,
               COUNT(*) AS tx_count
        FROM transactions
        WHERE status = 'Completed'
        GROUP BY SUBSTR(transaction_date, 1, 7)
        ORDER BY year_month
    """)).mappings().all()

    seg_rev = db.execute(text("""
        SELECT c.value_tier,
               ROUND(SUM(s.monthly_recurring_revenue), 2) AS mrr,
               COUNT(*) AS customers
        FROM customers c
        JOIN subscriptions s ON c.customer_id = s.customer_id
        GROUP BY c.value_tier
        ORDER BY mrr DESC
    """)).mappings().all()

    forecasts = db.query(RevenueForecast).order_by(RevenueForecast.forecast_month.asc()).all()

    return {
        "data_classification": "SYNTHETIC_DEMO (105,000+ transactional records)",
        "monthly_revenue_trend": [dict(r) for r in monthly_rows],
        "revenue_by_segment": [dict(r) for r in seg_rev],
        "forecasts": [
            {
                "month": f.forecast_month,
                "baseline_mrr": f.baseline_mrr,
                "no_action": f.projected_mrr_no_action,
                "with_retention": f.projected_mrr_with_retention,
                "confidence_low": f.confidence_low,
                "confidence_high": f.confidence_high,
                "method": f.model_method,
            }
            for f in forecasts
        ],
    }


@router.get("/churn")
def get_churn_intelligence(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    by_segment = db.execute(text("""
        SELECT value_tier, COUNT(*) AS total, SUM(churn_actual) AS churned,
               ROUND(AVG(churn_actual)*100, 2) AS churn_rate_pct
        FROM customers
        GROUP BY value_tier
    """)).mappings().all()

    by_tariff = db.execute(text("""
        SELECT tariff_plan_label, COUNT(*) AS total, SUM(churn_actual) AS churned,
               ROUND(AVG(churn_actual)*100, 2) AS churn_rate_pct
        FROM customers
        GROUP BY tariff_plan_label
    """)).mappings().all()

    by_complaint = db.execute(text("""
        SELECT CASE WHEN complains = 1 THEN 'Complaint Recorded' ELSE 'No Complaint' END AS status,
               COUNT(*) AS total, SUM(churn_actual) AS churned,
               ROUND(AVG(churn_actual)*100, 2) AS churn_rate_pct
        FROM customers
        GROUP BY complains
    """)).mappings().all()

    risk_dist = db.execute(text("""
        SELECT risk_tier, COUNT(*) AS customers,
               ROUND(SUM(expected_revenue_at_risk), 2) AS revenue_at_risk
        FROM churn_predictions
        GROUP BY risk_tier
    """)).mappings().all()

    return {
        "churn_by_segment": [dict(r) for r in by_segment],
        "churn_by_tariff": [dict(r) for r in by_tariff],
        "churn_by_complaint": [dict(r) for r in by_complaint],
        "risk_tier_distribution": [dict(r) for r in risk_dist],
    }


@router.get("/campaigns")
def get_campaign_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.execute(text("""
        SELECT rc.campaign_id, rc.campaign_name, rc.strategy_type, rc.budget,
               rc.discount_pct, rc.target_segment,
               COUNT(cr.result_id) AS targeted,
               SUM(cr.responded) AS responses,
               SUM(cr.retained) AS retained,
               ROUND(SUM(cr.offer_cost), 2) AS actual_spend,
               ROUND(SUM(cr.simulated_revenue_saved), 2) AS simulated_revenue_saved,
               ROUND((SUM(cr.simulated_revenue_saved) - SUM(cr.offer_cost))*100.0 / NULLIF(SUM(cr.offer_cost), 0), 2) AS roi_pct
        FROM retention_campaigns rc
        LEFT JOIN campaign_results cr ON rc.campaign_id = cr.campaign_id
        GROUP BY rc.campaign_id, rc.campaign_name, rc.strategy_type, rc.budget, rc.discount_pct, rc.target_segment
    """)).mappings().all()

    return {
        "data_classification": "SYNTHETIC_DEMO (Simulated Campaign Outcomes)",
        "campaigns": [dict(r) for r in rows],
    }

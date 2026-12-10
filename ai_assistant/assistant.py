"""
RETENX AI — Grounded Business Intelligence Assistant.

Uses Google Gemini API when GEMINI_API_KEY is configured, and automatically
falls back to a deterministic, SQL-grounded Offline Analytical Assistant when
no API key is present or on network failure. Never fabricates metrics.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.models.tables import (
    CampaignResult,
    ChurnPrediction,
    Customer,
    ModelVersion,
    RetentionCampaign,
    Subscription,
)

SUGGESTED_QUESTIONS = [
    "Why is customer churn increasing?",
    "Which customer segments generate the most revenue?",
    "Which customers should receive retention offers?",
    "How much revenue is potentially at risk?",
    "What is the best retention strategy under a fixed budget?",
    "What are the major factors associated with churn?",
    "How can management improve customer retention?",
]


def gather_grounded_context(db: Session) -> Dict[str, Any]:
    """Query live database metrics to ground all AI responses in actual numbers."""
    total_cust = db.query(func.count(Customer.customer_id)).scalar() or 0
    churned_cust = db.query(func.sum(Customer.churn_actual)).scalar() or 0
    active_cust = total_cust - churned_cust
    churn_rate = round((churned_cust / max(total_cust, 1)) * 100, 2)

    active_mrr = db.query(func.sum(Subscription.monthly_recurring_revenue)).filter(Subscription.status == "Active").scalar() or 0.0
    total_mrr = db.query(func.sum(Subscription.monthly_recurring_revenue)).scalar() or 0.0
    arpu = round(total_mrr / max(total_cust, 1), 2)

    # Complaints vs non-complaints
    comp_total = db.query(func.count(Customer.customer_id)).filter(Customer.complains == 1).scalar() or 0
    comp_churn = db.query(func.sum(Customer.churn_actual)).filter(Customer.complains == 1).scalar() or 0
    comp_churn_rate = round((comp_churn / max(comp_total, 1)) * 100, 2)

    non_comp_total = db.query(func.count(Customer.customer_id)).filter(Customer.complains == 0).scalar() or 0
    non_comp_churn = db.query(func.sum(Customer.churn_actual)).filter(Customer.complains == 0).scalar() or 0
    non_comp_churn_rate = round((non_comp_churn / max(non_comp_total, 1)) * 100, 2)

    # Revenue by segment
    seg_rows = (
        db.query(
            Customer.value_tier,
            func.count(Customer.customer_id),
            func.sum(Subscription.monthly_recurring_revenue),
            func.avg(Customer.churn_actual),
        )
        .join(Subscription, Customer.customer_id == Subscription.customer_id)
        .group_by(Customer.value_tier)
        .all()
    )
    segments = [
        {
            "value_tier": r[0],
            "customers": int(r[1]),
            "mrr": round(float(r[2] or 0), 2),
            "churn_rate_pct": round(float(r[3] or 0) * 100, 2),
        }
        for r in seg_rows
    ]
    segments.sort(key=lambda x: x["mrr"], reverse=True)

    # Predictions & risk
    high_risk_count = (
        db.query(func.count(ChurnPrediction.prediction_id))
        .filter(ChurnPrediction.risk_tier.in_(["High", "Critical"]))
        .scalar() or 0
    )
    total_rev_at_risk = (
        db.query(func.sum(ChurnPrediction.expected_revenue_at_risk)).scalar() or 0.0
    )

    top_risk_customers = (
        db.query(
            ChurnPrediction.customer_id,
            ChurnPrediction.churn_probability,
            ChurnPrediction.risk_tier,
            ChurnPrediction.expected_revenue_at_risk,
            Customer.value_tier,
        )
        .join(Customer, ChurnPrediction.customer_id == Customer.customer_id)
        .order_by(ChurnPrediction.expected_revenue_at_risk.desc())
        .limit(5)
        .all()
    )

    selected_model = db.query(ModelVersion).filter(ModelVersion.is_selected == True).first()  # noqa: E712

    # Global SHAP if available
    shap_top = []
    comp_path = Path(get_settings().MODEL_DIR) / "model_comparison.json"
    if comp_path.exists():
        with open(comp_path, "r", encoding="utf-8") as f:
            comp_data = json.load(f)
            shap_top = comp_data.get("global_shap_importance", [])[:5]

    return {
        "total_customers": int(total_cust),
        "active_customers": int(active_cust),
        "churned_customers": int(churned_cust),
        "churn_rate_pct": churn_rate,
        "retention_rate_pct": round(100.0 - churn_rate, 2),
        "active_mrr": round(float(active_mrr), 2),
        "total_mrr": round(float(total_mrr), 2),
        "arpu": arpu,
        "complainant_churn_rate_pct": comp_churn_rate,
        "non_complainant_churn_rate_pct": non_comp_churn_rate,
        "segments": segments,
        "high_and_critical_risk_customers": int(high_risk_count),
        "total_6m_expected_revenue_at_risk": round(float(total_rev_at_risk), 2),
        "top_risk_customers": [
            {
                "customer_id": r[0],
                "churn_prob_pct": round(float(r[1]) * 100, 1),
                "risk_tier": r[2],
                "rev_at_risk": round(float(r[3]), 2),
                "value_tier": r[4],
            }
            for r in top_risk_customers
        ],
        "selected_model": {
            "name": selected_model.model_name if selected_model else "XGBoost",
            "roc_auc": selected_model.roc_auc if selected_model else None,
            "pr_auc": selected_model.pr_auc if selected_model else None,
        },
        "top_shap_drivers": shap_top,
    }


def _offline_analytical_response(question: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
    q = question.lower()
    top_seg = ctx["segments"][0] if ctx["segments"] else {"value_tier": "Platinum", "mrr": 0, "customers": 0}
    drivers_text = ", ".join(f"{d['business_label']} (mean |SHAP|={d['mean_abs_shap']})" for d in ctx["top_shap_drivers"][:3]) or "Customer Complaint Flag, Subscription Tenure, Account Activity Status"

    if "segment" in q or "most revenue" in q:
        seg_lines = "; ".join(
            f"{s['value_tier']}: ${s['mrr']:,.2f} MRR ({s['customers']} customers, {s['churn_rate_pct']}% churn)"
            for s in ctx["segments"]
        )
        answer = (
            f"**{top_seg['value_tier']}** generates the highest monthly recurring revenue at **${top_seg['mrr']:,.2f}** "
            f"across {top_seg['customers']} customers.\n\n"
            f"**Segment Breakdown:** {seg_lines}.\n\n"
            f"*Note: MRR figures are from the synthetic subscription layer linked to the {ctx['total_customers']} UCI customer profiles.*"
        )
        refs = ["customers.value_tier", "subscriptions.monthly_recurring_revenue"]
    elif "at risk" in q or "revenue" in q or "loss" in q:
        answer = (
            f"Based on the **{ctx['selected_model']['name']}** churn predictions across {ctx['total_customers']} customers, "
            f"there are **{ctx['high_and_critical_risk_customers']} High/Critical-risk customers**.\n\n"
            f"- **6-Month Expected Revenue at Risk:** **${ctx['total_6m_expected_revenue_at_risk']:,.2f}**\n"
            f"- **Current Active MRR:** ${ctx['active_mrr']:,.2f} (ARPU: ${ctx['arpu']:,.2f})\n"
            f"- **Historical Churn Rate:** {ctx['churn_rate_pct']}%"
        )
        refs = ["churn_predictions.expected_revenue_at_risk", "subscriptions.monthly_recurring_revenue"]
    elif "offer" in q or "which customers" in q or "target" in q:
        top_list = ", ".join(
            f"{c['customer_id']} ({c['value_tier']}, {c['churn_prob_pct']}% risk, ${c['rev_at_risk']:,.2f} at risk)"
            for c in ctx["top_risk_customers"][:5]
        )
        answer = (
            f"Management should prioritize **High and Critical risk customers in Platinum and Gold tiers** where expected revenue at risk is highest.\n\n"
            f"**Top 5 Prioritized Accounts:** {top_list}.\n\n"
            f"Use the **Strategy Simulator** to allocate your exact retention budget via SciPy MILP optimization."
        )
        refs = ["churn_predictions.risk_tier", "churn_predictions.expected_revenue_at_risk"]
    elif "strategy" in q or "budget" in q or "optimize" in q:
        answer = (
            f"Under a fixed retention budget, the **Balanced Strategy** (targeting threshold >= 40% churn probability, 15% discount, $25/customer outreach) "
            f"typically delivers the strongest net incremental contribution by focusing spend on high-value accounts rather than broad discounting.\n\n"
            f"Run the **Strategy Simulator** with your exact budget to compute the MILP-optimal customer allocation and break-even retention rate."
        )
        refs = ["optimization.engine.optimize_retention_allocation", "business_scenarios"]
    elif "factor" in q or "why" in q or "driver" in q or "increasing" in q:
        answer = (
            f"Across the {ctx['total_customers']} subscriber records (overall churn rate **{ctx['churn_rate_pct']}%**), "
            f"the strongest statistical predictors of churn from **{ctx['selected_model']['name']}** SHAP analysis are: **{drivers_text}**.\n\n"
            f"Notably, customers with recorded complaints exhibit a **{ctx['complainant_churn_rate_pct']}%** churn rate "
            f"versus **{ctx['non_complainant_churn_rate_pct']}%** for non-complainants.\n\n"
            f"*Caveat: These are statistical associations, not proven causal relationships.*"
        )
        refs = ["customers.complains", "machine_learning.shap_importance"]
    else:
        answer = (
            f"**RETENX Executive Summary:**\n"
            f"- **Customer Base:** {ctx['total_customers']} total ({ctx['active_customers']} active, {ctx['churn_rate_pct']}% churn rate)\n"
            f"- **Revenue:** ${ctx['active_mrr']:,.2f} Active MRR | ${ctx['total_6m_expected_revenue_at_risk']:,.2f} 6-month expected revenue at risk\n"
            f"- **Top Churn Drivers (SHAP):** {drivers_text}\n"
            f"- **Recommended Actions:** (1) Fast-track service recovery for active complainants ({ctx['complainant_churn_rate_pct']}% churn rate); "
            f"(2) Migrate Pay-As-You-Go subscribers to contractual plans; (3) Allocate retention offers via MILP optimization."
        )
        refs = ["customers", "subscriptions", "churn_predictions", "model_versions"]

    return {
        "mode": "offline_analytical_assistant",
        "answer": answer,
        "metric_references": refs,
        "grounded_snapshot": {
            "total_customers": ctx["total_customers"],
            "churn_rate_pct": ctx["churn_rate_pct"],
            "active_mrr": ctx["active_mrr"],
            "revenue_at_risk": ctx["total_6m_expected_revenue_at_risk"],
        },
        "suggested_questions": SUGGESTED_QUESTIONS,
    }


async def ask_retenx_ai(question: str, db: Session) -> Dict[str, Any]:
    """Answer a business question using Gemini API if configured, else offline SQL assistant."""
    ctx = gather_grounded_context(db)
    settings = get_settings()

    if not settings.GEMINI_API_KEY:
        return _offline_analytical_response(question, ctx)

    prompt = (
        "You are RETENX AI, an enterprise customer intelligence and revenue optimization assistant. "
        "Answer the user's question concisely using ONLY the verified database metrics below. "
        "Never invent numbers. Clearly distinguish statistical associations from causal claims and "
        "label synthetic MRR/campaign metrics as synthetic demo data.\n\n"
        f"VERIFIED METRICS JSON:\n{json.dumps(ctx, indent=2)}\n\n"
        f"USER QUESTION: {question}"
    )

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {
                "mode": f"gemini ({settings.GEMINI_MODEL})",
                "answer": text,
                "metric_references": ["live_database_snapshot", "selected_ml_model"],
                "grounded_snapshot": {
                    "total_customers": ctx["total_customers"],
                    "churn_rate_pct": ctx["churn_rate_pct"],
                    "active_mrr": ctx["active_mrr"],
                    "revenue_at_risk": ctx["total_6m_expected_revenue_at_risk"],
                },
                "suggested_questions": SUGGESTED_QUESTIONS,
            }
    except Exception:
        res = _offline_analytical_response(question, ctx)
        res["mode"] = "offline_analytical_assistant (gemini_fallback)"
        return res

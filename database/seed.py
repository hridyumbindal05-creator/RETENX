"""
RETENX Database Initialization & Idempotent Seeding Script.

Creates all 17 relational tables, seeds demo users, segments, customers,
synthetic transactional tables (105,000+ transactions), and analytical views.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import bcrypt
import pandas as pd
from sqlalchemy import text

from backend.app.core.database import Base, SessionLocal, engine
from backend.app.models.tables import (
    AuditLog,
    BusinessScenario,
    CampaignResult,
    Customer,
    CustomerInteraction,
    CustomerSegment,
    Payment,
    Recommendation,
    RetentionCampaign,
    RevenueForecast,
    Subscription,
    SubscriptionPlan,
    SupportTicket,
    Transaction,
    User,
)


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def init_and_seed_database(
    processed_dir: Path = Path("data/processed"),
    synthetic_dir: Path = Path("data/synthetic"),
    force_reseed: bool = False,
) -> Dict[str, int]:
    """Create tables and seed data idempotently."""
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing_customers = db.query(Customer).count()
        if existing_customers > 0 and not force_reseed:
            return {
                "users": db.query(User).count(),
                "customers": existing_customers,
                "transactions": db.query(Transaction).count(),
                "status": 0,  # already seeded
            }

        if force_reseed:
            # Clear in reverse dependency order
            for model in [
                AuditLog, Recommendation, BusinessScenario, RevenueForecast,
                CampaignResult, RetentionCampaign, SupportTicket, CustomerInteraction,
                Payment, Transaction, Subscription, SubscriptionPlan, Customer, CustomerSegment, User,
            ]:
                db.query(model).delete()
            db.commit()

        # 1. Seed Users (demo analyst + admin)
        demo_user = User(
            email="demo@retenx.ai",
            full_name="Hridyum Bindal (Demo Analyst)",
            hashed_password=hash_password("RetenxDemo2026!"),
            role="admin",
            is_active=True,
        )
        analyst_user = User(
            email="analyst@retenx.ai",
            full_name="Senior Business Analyst",
            hashed_password=hash_password("Analyst2026!"),
            role="analyst",
            is_active=True,
        )
        db.add_all([demo_user, analyst_user])
        db.flush()

        # 2. Seed Customer Segments
        segments = [
            CustomerSegment(segment_name="Platinum", description="Top 25% customer value tier", value_tier="Platinum", min_score=75.0, max_score=100.0),
            CustomerSegment(segment_name="Gold", description="Upper-middle 25% customer value tier", value_tier="Gold", min_score=50.0, max_score=74.99),
            CustomerSegment(segment_name="Silver", description="Lower-middle 25% customer value tier", value_tier="Silver", min_score=25.0, max_score=49.99),
            CustomerSegment(segment_name="Bronze", description="Entry 25% customer value tier", value_tier="Bronze", min_score=0.0, max_score=24.99),
        ]
        db.add_all(segments)
        db.flush()
        seg_map = {s.value_tier: s.segment_id for s in segments}

        # 3. Seed Customers from UCI Cleaned CSV
        uci_df = pd.read_csv(processed_dir / "iranian_churn_clean.csv")
        customer_objs = []
        for _, r in uci_df.iterrows():
            customer_objs.append(
                Customer(
                    customer_id=str(r["customer_id"]),
                    owner_user_id=None,  # shared enterprise dataset visible to authenticated analysts
                    segment_id=seg_map.get(str(r["value_tier"])),
                    age=int(r["age"]),
                    age_group=int(r["age_group"]),
                    tariff_plan=int(r["tariff_plan"]),
                    tariff_plan_label=str(r["tariff_plan_label"]),
                    status=int(r["status"]),
                    status_label=str(r["status_label"]),
                    subscription_length=int(r["subscription_length"]),
                    tenure_bucket=str(r["tenure_bucket"]),
                    charge_amount=int(r["charge_amount"]),
                    call_failure=int(r["call_failure"]),
                    complains=int(r["complains"]),
                    seconds_of_use=int(r["seconds_of_use"]),
                    frequency_of_use=int(r["frequency_of_use"]),
                    frequency_of_sms=int(r["frequency_of_sms"]),
                    distinct_called_numbers=int(r["distinct_called_numbers"]),
                    customer_value=float(r["customer_value"]),
                    value_tier=str(r["value_tier"]),
                    engagement_score=float(r["engagement_score"]),
                    avg_call_duration_sec=float(r["avg_call_duration_sec"]),
                    call_failure_rate=float(r["call_failure_rate"]),
                    churn_actual=int(r["churn"]),
                    data_source=str(r["data_source"]),
                )
            )
        db.bulk_save_objects(customer_objs)
        db.commit()

        # 4. Bulk load synthetic tables using pandas to_sql for speed on 105k+ rows
        conn = engine
        pd.read_csv(synthetic_dir / "subscription_plans.csv").to_sql("subscription_plans", conn, if_exists="append", index=False)
        pd.read_csv(synthetic_dir / "subscriptions.csv").to_sql("subscriptions", conn, if_exists="append", index=False)
        pd.read_csv(synthetic_dir / "transactions.csv").to_sql("transactions", conn, if_exists="append", index=False, chunksize=10000)
        pd.read_csv(synthetic_dir / "payments.csv").to_sql("payments", conn, if_exists="append", index=False, chunksize=10000)
        pd.read_csv(synthetic_dir / "support_tickets.csv").to_sql("support_tickets", conn, if_exists="append", index=False, chunksize=5000)
        pd.read_csv(synthetic_dir / "interactions.csv").to_sql("customer_interactions", conn, if_exists="append", index=False, chunksize=5000)
        pd.read_csv(synthetic_dir / "campaigns.csv").to_sql("retention_campaigns", conn, if_exists="append", index=False)
        pd.read_csv(synthetic_dir / "campaign_results.csv").to_sql("campaign_results", conn, if_exists="append", index=False, chunksize=5000)

        # 5. Seed initial Revenue Forecasts (6-month horizon)
        subs_df = pd.read_csv(synthetic_dir / "subscriptions.csv")
        active_mrr = float(subs_df[subs_df["status"] == "Active"]["monthly_recurring_revenue"].sum())
        churned_mrr = float(subs_df[subs_df["status"] == "Churned"]["monthly_recurring_revenue"].sum())
        monthly_decay = 0.022

        forecasts = []
        for i in range(1, 7):
            month_str = f"2027-{i:02d}"
            no_action = round(active_mrr * ((1 - monthly_decay) ** i), 2)
            with_ret = round(active_mrr * ((1 - monthly_decay * 0.55) ** i), 2)
            forecasts.append(
                RevenueForecast(
                    forecast_month=month_str,
                    baseline_mrr=round(active_mrr, 2),
                    projected_mrr_no_action=no_action,
                    projected_mrr_with_retention=with_ret,
                    confidence_low=round(with_ret * 0.94, 2),
                    confidence_high=round(with_ret * 1.06, 2),
                    model_method="Exponential Churn-Adjusted Baseline (Synthetic MRR)",
                )
            )
        db.add_all(forecasts)

        # 6. Seed Grounded Recommendations
        recs = [
            Recommendation(
                user_id=demo_user.id,
                category="Churn Mitigation",
                priority="Critical",
                title="Prioritize Service Recovery for Active Complainants",
                rationale="Customers with recorded complaints exhibit significantly elevated churn rates compared to non-complainants in the UCI Iranian Churn dataset.",
                estimated_impact="Targets highest-risk cohort representing concentrated MRR at risk",
                data_grounding="UCI Iranian Churn: complains=1 vs complains=0 churn differential",
            ),
            Recommendation(
                user_id=demo_user.id,
                category="Pricing & Contracts",
                priority="High",
                title="Incentivize Pay-As-You-Go to Contractual Plan Migration",
                rationale="Pay-As-You-Go subscribers show higher volatility and lower tenure stability than Contractual subscribers.",
                estimated_impact="Improves 12-month retention stability and predictable MRR",
                data_grounding="UCI Iranian Churn: tariff_plan=1 vs tariff_plan=2 churn & tenure",
            ),
            Recommendation(
                user_id=demo_user.id,
                category="Budget Optimization",
                priority="High",
                title="Shift Retention Spend Toward High-Value High-Risk Customers",
                rationale="Constrained optimization allocates fixed campaign budgets to maximize expected recovered CLV rather than uniform discounting.",
                estimated_impact="Higher simulated ROI under Balanced strategy vs untargeted campaigns",
                data_grounding="SciPy MILP / Greedy Value-Weighted Allocation + Synthetic Campaign ROI",
            ),
        ]
        db.add_all(recs)
        db.add(
            AuditLog(
                user_id=demo_user.id,
                action="DATABASE_SEED",
                resource="all_tables",
                details=f"Seeded {len(uci_df)} customers and {len(subs_df)} subscriptions.",
            )
        )
        db.commit()

        # Create SQLite-compatible analytical view
        db.execute(text("""
            CREATE VIEW IF NOT EXISTS vw_customer_360 AS
            SELECT
                c.customer_id,
                c.value_tier,
                c.tariff_plan_label,
                c.status_label,
                c.subscription_length,
                c.tenure_bucket,
                c.complains,
                c.customer_value,
                c.engagement_score,
                c.churn_actual,
                s.subscription_id,
                s.monthly_recurring_revenue
            FROM customers c
            LEFT JOIN subscriptions s ON c.customer_id = s.customer_id
        """))
        db.commit()

        return {
            "users": db.query(User).count(),
            "customers": db.query(Customer).count(),
            "transactions": db.query(Transaction).count(),
            "status": 1,
        }


if __name__ == "__main__":
    res = init_and_seed_database()
    print("Database seed result:", res)

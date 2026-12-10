"""
RETENX Power BI Star Schema & Excel Workbook Exporter.

Generates Power BI-ready Fact and Dimension CSVs in power_bi/data/
and a multi-sheet Excel analytical workbook.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill
import pandas as pd

from backend.app.core.database import SessionLocal
from backend.app.services.reporting import generate_executive_excel


def export_powerbi_star_schema(
    processed_dir: Path = Path("data/processed"),
    synthetic_dir: Path = Path("data/synthetic"),
    pbi_dir: Path = Path("power_bi"),
) -> dict:
    data_dir = pbi_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Dimension: Customer
    cust_df = pd.read_csv(processed_dir / "iranian_churn_clean.csv")
    dim_customer = cust_df[[
        "customer_id", "age", "age_group", "tariff_plan_label", "status_label",
        "subscription_length", "tenure_bucket", "complains", "customer_value",
        "value_tier", "engagement_score", "churn", "data_source",
    ]].copy()
    dim_customer.to_csv(data_dir / "dim_customer.csv", index=False)

    # Dimension: Plan
    dim_plan = pd.read_csv(synthetic_dir / "subscription_plans.csv")
    dim_plan.to_csv(data_dir / "dim_plan.csv", index=False)

    # Dimension: Campaign
    dim_campaign = pd.read_csv(synthetic_dir / "campaigns.csv")
    dim_campaign.to_csv(data_dir / "dim_campaign.csv", index=False)

    # Dimension: Date (2025-01-01 to 2026-12-31)
    dates = pd.date_range("2025-01-01", "2026-12-31", freq="D")
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y-%m-%d"),
        "year": dates.year,
        "quarter": "Q" + dates.quarter.astype(str),
        "month_num": dates.month,
        "month_name": dates.strftime("%b"),
        "year_month": dates.strftime("%Y-%m"),
    })
    dim_date.to_csv(data_dir / "dim_date.csv", index=False)

    # Fact: Subscriptions
    fact_subs = pd.read_csv(synthetic_dir / "subscriptions.csv")
    fact_subs.to_csv(data_dir / "fact_subscriptions.csv", index=False)

    # Fact: Transactions
    fact_tx = pd.read_csv(synthetic_dir / "transactions.csv")
    fact_tx.to_csv(data_dir / "fact_transactions.csv", index=False)

    # Fact: Campaign Results
    fact_cmp = pd.read_csv(synthetic_dir / "campaign_results.csv")
    fact_cmp.to_csv(data_dir / "fact_campaign_results.csv", index=False)

    # Fact: Churn Predictions from DB
    with SessionLocal() as db:
        rows = db.execute(
            "SELECT customer_id, churn_probability, risk_tier, expected_revenue_at_risk, top_risk_factor FROM churn_predictions"
        ).fetchall() if False else None
        from backend.app.models.tables import ChurnPrediction
        preds = db.query(ChurnPrediction).all()
        fact_preds = pd.DataFrame([
            {
                "customer_id": p.customer_id,
                "churn_probability": p.churn_probability,
                "risk_tier": p.risk_tier,
                "expected_revenue_at_risk": p.expected_revenue_at_risk,
                "top_risk_factor": p.top_risk_factor,
            }
            for p in preds
        ])
        fact_preds.to_csv(data_dir / "fact_churn_predictions.csv", index=False)

        # Also export Excel workbook into power_bi/
        excel_path = generate_executive_excel(db, pbi_dir)

    return {
        "dim_customer_rows": len(dim_customer),
        "fact_transactions_rows": len(fact_tx),
        "fact_churn_predictions_rows": len(fact_preds),
        "excel_workbook": str(excel_path),
    }


if __name__ == "__main__":
    print(export_powerbi_star_schema())

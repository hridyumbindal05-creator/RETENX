"""
RETENX Deterministic Synthetic Transactional Dataset Generator.

Generates 100,000+ realistic transactional, subscription, payment, support,
and retention campaign records linked to the customer base for large-scale
business analytics demonstration.

IMPORTANT: All records generated here are explicitly tagged SYNTHETIC_DEMO
and must never be represented as real company observations.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd


PLANS = [
    {"plan_id": 1, "plan_name": "Starter Pay-As-You-Go", "billing_cycle": "Monthly", "monthly_fee": 19.0, "tier": "Basic"},
    {"plan_id": 2, "plan_name": "Standard Mobile", "billing_cycle": "Monthly", "monthly_fee": 35.0, "tier": "Standard"},
    {"plan_id": 3, "plan_name": "Business Pro", "billing_cycle": "Monthly", "monthly_fee": 65.0, "tier": "Pro"},
    {"plan_id": 4, "plan_name": "Enterprise Unlimited", "billing_cycle": "Annual", "monthly_fee": 120.0, "tier": "Enterprise"},
]

CHANNELS = ["Mobile App", "Web Portal", "Auto-Pay", "Branch/POS", "API Billing"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "Bank Transfer", "Digital Wallet"]
TICKET_CATEGORIES = ["Billing Dispute", "Network Quality", "Plan Change", "Technical Support", "Cancellation Inquiry"]
INTERACTION_TYPES = ["App Session", "Email Open", "Support Chat", "SMS Notification", "Account Review"]


def generate_synthetic_datasets(
    uci_clean_path: Path = Path("data/processed/iranian_churn_clean.csv"),
    synthetic_dir: Path = Path("data/synthetic"),
    seed: int = 42,
    target_transactions: int = 105_000,
) -> Dict[str, Any]:
    """Generate deterministic synthetic enterprise datasets (100,000+ transactions)."""
    synthetic_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    if not uci_clean_path.exists():
        raise FileNotFoundError(f"Cleaned UCI dataset not found at {uci_clean_path}. Run ETL first.")

    uci_df = pd.read_csv(uci_clean_path)
    n_customers = len(uci_df)

    # Map UCI customers to synthetic subscription plans & realistic monthly revenue
    # Charge amount 0..10 and tariff_plan 1..2 guide plan assignment
    plan_ids = np.where(
        uci_df["tariff_plan"] == 2,
        np.where(uci_df["charge_amount"] >= 4, 4, 3),
        np.where(uci_df["charge_amount"] >= 2, 2, 1),
    )
    plan_fee_map = {p["plan_id"]: p["monthly_fee"] for p in PLANS}
    base_mrr = pd.Series(plan_ids).map(plan_fee_map).values

    # Anchor dates across 24 months: 2025-01-01 to 2026-12-01
    end_date = datetime(2026, 12, 1)
    start_dates = [
        end_date - timedelta(days=int(m) * 30)
        for m in np.clip(uci_df["subscription_length"].values, 1, 60)
    ]

    # 1. Subscriptions table (3,150 rows)
    subscriptions = pd.DataFrame({
        "subscription_id": [f"SUB-{i+1:05d}" for i in range(n_customers)],
        "customer_id": uci_df["customer_id"],
        "plan_id": plan_ids,
        "start_date": [d.strftime("%Y-%m-%d") for d in start_dates],
        "status": np.where(uci_df["churn"] == 1, "Churned", np.where(uci_df["status"] == 1, "Active", "Paused")),
        "monthly_recurring_revenue": np.round(base_mrr * rng.uniform(0.92, 1.15, size=n_customers), 2),
        "auto_renew": np.where(uci_df["tariff_plan"] == 2, 1, rng.choice([0, 1], size=n_customers, p=[0.45, 0.55])),
        "data_source": "SYNTHETIC_DEMO",
    })

    # 2. Transactions table (105,000 rows across 24 months)
    # Weight transaction frequency by customer frequency_of_use and subscription_length
    weights = np.maximum(uci_df["frequency_of_use"].values + 5, 1).astype(float)
    weights /= weights.sum()

    cust_indices = rng.choice(n_customers, size=target_transactions, replace=True, p=weights)
    month_offsets = rng.integers(0, 24, size=target_transactions)
    day_offsets = rng.integers(0, 28, size=target_transactions)

    base_start = datetime(2025, 1, 1)
    tx_dates = [
        (base_start + timedelta(days=int(m) * 30 + int(d))).strftime("%Y-%m-%d")
        for m, d in zip(month_offsets, day_offsets)
    ]

    tx_types = rng.choice(
        ["Subscription Renewal", "Usage Overage", "Add-on Pack", "Discount Credit"],
        size=target_transactions,
        p=[0.62, 0.20, 0.13, 0.05],
    )
    cust_mrr = subscriptions["monthly_recurring_revenue"].values[cust_indices]
    multipliers = np.where(
        tx_types == "Subscription Renewal", 1.0,
        np.where(tx_types == "Usage Overage", rng.uniform(0.15, 0.45, size=target_transactions),
        np.where(tx_types == "Add-on Pack", rng.uniform(0.10, 0.35, size=target_transactions),
                 -rng.uniform(0.05, 0.20, size=target_transactions)))
    )
    tx_amounts = np.round(cust_mrr * multipliers, 2)

    transactions = pd.DataFrame({
        "transaction_id": [f"TXN-{i+1:07d}" for i in range(target_transactions)],
        "customer_id": uci_df["customer_id"].values[cust_indices],
        "subscription_id": subscriptions["subscription_id"].values[cust_indices],
        "transaction_date": tx_dates,
        "transaction_type": tx_types,
        "amount": tx_amounts,
        "channel": rng.choice(CHANNELS, size=target_transactions, p=[0.35, 0.25, 0.25, 0.08, 0.07]),
        "status": rng.choice(["Completed", "Pending", "Failed"], size=target_transactions, p=[0.95, 0.02, 0.03]),
        "data_source": "SYNTHETIC_DEMO",
    })

    # 3. Payments table (subset of completed/failed transactions, ~65,000 rows)
    renewal_mask = transactions["transaction_type"] == "Subscription Renewal"
    pay_tx = transactions[renewal_mask].copy()
    payments = pd.DataFrame({
        "payment_id": [f"PAY-{i+1:07d}" for i in range(len(pay_tx))],
        "transaction_id": pay_tx["transaction_id"].values,
        "customer_id": pay_tx["customer_id"].values,
        "payment_date": pay_tx["transaction_date"].values,
        "payment_method": rng.choice(PAYMENT_METHODS, size=len(pay_tx), p=[0.45, 0.25, 0.15, 0.15]),
        "amount": np.maximum(pay_tx["amount"].values, 0.0),
        "payment_status": np.where(pay_tx["status"].values == "Failed", "Failed", "Paid"),
        "data_source": "SYNTHETIC_DEMO",
    })

    # 4. Support Tickets (~6,500 rows, higher rate for customers with complains == 1)
    ticket_probs = np.where(uci_df["complains"].values == 1, 0.85, 0.25)
    ticket_counts = rng.poisson(lam=ticket_probs * 2.5)
    ticket_rows = []
    tid = 1
    for idx, cnt in enumerate(ticket_counts):
        for _ in range(int(cnt)):
            created = base_start + timedelta(days=int(rng.integers(0, 700)))
            ticket_rows.append({
                "ticket_id": f"TKT-{tid:06d}",
                "customer_id": uci_df["customer_id"].iloc[idx],
                "created_date": created.strftime("%Y-%m-%d"),
                "category": str(rng.choice(TICKET_CATEGORIES)),
                "priority": str(rng.choice(["Low", "Medium", "High", "Critical"], p=[0.3, 0.4, 0.2, 0.1])),
                "resolution_hours": round(float(rng.uniform(1.5, 72.0)), 1),
                "satisfaction_score": int(rng.choice([1, 2, 3, 4, 5], p=[0.1, 0.15, 0.25, 0.3, 0.2])),
                "status": str(rng.choice(["Resolved", "Closed", "Escalated"], p=[0.6, 0.3, 0.1])),
                "data_source": "SYNTHETIC_DEMO",
            })
            tid += 1
    support_tickets = pd.DataFrame(ticket_rows)

    # 5. Customer Interactions (~15,000 rows)
    n_interactions = 15_000
    int_indices = rng.choice(n_customers, size=n_interactions, replace=True)
    interactions = pd.DataFrame({
        "interaction_id": [f"INT-{i+1:06d}" for i in range(n_interactions)],
        "customer_id": uci_df["customer_id"].values[int_indices],
        "interaction_date": [
            (base_start + timedelta(days=int(rng.integers(0, 700)))).strftime("%Y-%m-%d")
            for _ in range(n_interactions)
        ],
        "interaction_type": rng.choice(INTERACTION_TYPES, size=n_interactions),
        "sentiment_score": np.round(rng.uniform(-1.0, 1.0, size=n_interactions), 2),
        "data_source": "SYNTHETIC_DEMO",
    })

    # 6. Retention Campaigns & Campaign Results (4 campaigns, ~1,800 targeted customers)
    campaigns = pd.DataFrame([
        {
            "campaign_id": "CMP-001",
            "campaign_name": "Q1 Proactive Loyalty Discount",
            "strategy_type": "Balanced",
            "start_date": "2026-01-15",
            "end_date": "2026-03-15",
            "budget": 15000.0,
            "cost_per_customer": 25.0,
            "discount_pct": 15.0,
            "target_segment": "High Risk - Gold/Platinum",
            "data_source": "SYNTHETIC_DEMO",
        },
        {
            "campaign_id": "CMP-002",
            "campaign_name": "Complaint Recovery Outreach",
            "strategy_type": "Aggressive",
            "start_date": "2026-04-01",
            "end_date": "2026-06-01",
            "budget": 12000.0,
            "cost_per_customer": 30.0,
            "discount_pct": 20.0,
            "target_segment": "Recent Complainants",
            "data_source": "SYNTHETIC_DEMO",
        },
        {
            "campaign_id": "CMP-003",
            "campaign_name": "Contract Upgrade Incentive",
            "strategy_type": "Conservative",
            "start_date": "2026-07-01",
            "end_date": "2026-09-01",
            "budget": 8000.0,
            "cost_per_customer": 18.0,
            "discount_pct": 10.0,
            "target_segment": "Pay-As-You-Go Loyalists",
            "data_source": "SYNTHETIC_DEMO",
        },
        {
            "campaign_id": "CMP-004",
            "campaign_name": "Year-End Win-Back Sprint",
            "strategy_type": "Balanced",
            "start_date": "2026-10-01",
            "end_date": "2026-11-30",
            "budget": 18000.0,
            "cost_per_customer": 28.0,
            "discount_pct": 18.0,
            "target_segment": "Critical Churn Risk",
            "data_source": "SYNTHETIC_DEMO",
        },
    ])

    result_rows = []
    rid = 1
    for _, cmp in campaigns.iterrows():
        n_target = int(cmp["budget"] // cmp["cost_per_customer"])
        chosen = rng.choice(n_customers, size=min(n_target, n_customers), replace=False)
        for idx in chosen:
            responded = int(rng.random() < 0.34)
            retained = int(responded and (rng.random() < 0.72))
            mrr_val = float(subscriptions["monthly_recurring_revenue"].iloc[idx])
            rev_saved = round(mrr_val * 6.0, 2) if retained else 0.0
            result_rows.append({
                "result_id": f"RES-{rid:06d}",
                "campaign_id": cmp["campaign_id"],
                "customer_id": uci_df["customer_id"].iloc[idx],
                "offer_cost": float(cmp["cost_per_customer"]),
                "responded": responded,
                "retained": retained,
                "simulated_revenue_saved": rev_saved,
                "data_source": "SYNTHETIC_DEMO",
            })
            rid += 1
    campaign_results = pd.DataFrame(result_rows)

    # Save CSVs
    plans_df = pd.DataFrame(PLANS)
    plans_df.to_csv(synthetic_dir / "subscription_plans.csv", index=False)
    subscriptions.to_csv(synthetic_dir / "subscriptions.csv", index=False)
    transactions.to_csv(synthetic_dir / "transactions.csv", index=False)
    payments.to_csv(synthetic_dir / "payments.csv", index=False)
    support_tickets.to_csv(synthetic_dir / "support_tickets.csv", index=False)
    interactions.to_csv(synthetic_dir / "interactions.csv", index=False)
    campaigns.to_csv(synthetic_dir / "campaigns.csv", index=False)
    campaign_results.to_csv(synthetic_dir / "campaign_results.csv", index=False)

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "data_classification": "SYNTHETIC_DEMO",
        "record_counts": {
            "subscription_plans": int(len(plans_df)),
            "subscriptions": int(len(subscriptions)),
            "transactions": int(len(transactions)),
            "payments": int(len(payments)),
            "support_tickets": int(len(support_tickets)),
            "interactions": int(len(interactions)),
            "campaigns": int(len(campaigns)),
            "campaign_results": int(len(campaign_results)),
            "total_synthetic_records": int(
                len(plans_df) + len(subscriptions) + len(transactions) + len(payments)
                + len(support_tickets) + len(interactions) + len(campaigns) + len(campaign_results)
            ),
        },
    }
    with open(synthetic_dir / "synthetic_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return manifest


if __name__ == "__main__":
    m = generate_synthetic_datasets()
    print(f"Synthetic generation complete: {m['record_counts']['total_synthetic_records']} total records.")

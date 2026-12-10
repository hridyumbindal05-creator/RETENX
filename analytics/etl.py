"""
RETENX Automated ETL Pipeline for UCI Iranian Churn Dataset.

Downloads, profiles, validates, cleans, engineers features, and generates
a comprehensive Data Quality Report while preserving the original raw dataset.
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd
import requests

UCI_DOWNLOAD_URL = "https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip"

COLUMN_RENAME_MAP = {
    "Call  Failure": "call_failure",
    "Call Failure": "call_failure",
    "Complains": "complains",
    "Subscription  Length": "subscription_length",
    "Subscription Length": "subscription_length",
    "Charge  Amount": "charge_amount",
    "Charge Amount": "charge_amount",
    "Seconds of Use": "seconds_of_use",
    "Frequency of use": "frequency_of_use",
    "Frequency of SMS": "frequency_of_sms",
    "Distinct Called Numbers": "distinct_called_numbers",
    "Age Group": "age_group",
    "Tariff Plan": "tariff_plan",
    "Status": "status",
    "Age": "age",
    "Customer Value": "customer_value",
    "FN": "fn",
    "FP": "fp",
    "Churn": "churn",
}

EXPECTED_COLUMNS = [
    "call_failure",
    "complains",
    "subscription_length",
    "charge_amount",
    "seconds_of_use",
    "frequency_of_use",
    "frequency_of_sms",
    "distinct_called_numbers",
    "age_group",
    "tariff_plan",
    "status",
    "age",
    "customer_value",
    "churn",
]


def download_uci_dataset(raw_dir: Path) -> Path:
    """Download UCI Iranian Churn dataset if not already present locally."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_csv_path = raw_dir / "Customer_Churn_UCI_original.csv"
    if raw_csv_path.exists() and raw_csv_path.stat().st_size > 10_000:
        return raw_csv_path

    resp = requests.get(UCI_DOWNLOAD_URL, timeout=60)
    resp.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise FileNotFoundError("No CSV file found inside UCI Iranian Churn zip archive.")
        with zf.open(csv_names[0]) as src, open(raw_csv_path, "wb") as dst:
            dst.write(src.read())

    return raw_csv_path


def _detect_outliers_iqr(series: pd.Series) -> Dict[str, Any]:
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outlier_count = int(((series < lower) | (series > upper)).sum())
    return {
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(iqr, 4),
        "lower_bound": round(lower, 4),
        "upper_bound": round(upper, 4),
        "outlier_count": outlier_count,
        "outlier_pct": round(outlier_count / max(len(series), 1) * 100, 2),
    }


def run_uci_etl(
    raw_dir: Path = Path("data/raw"),
    processed_dir: Path = Path("data/processed"),
) -> Dict[str, Any]:
    """Execute full ETL pipeline on the UCI Iranian Churn dataset."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    raw_csv_path = download_uci_dataset(raw_dir)

    df_raw = pd.read_csv(raw_csv_path)
    raw_row_count = int(len(df_raw))
    raw_col_count = int(df_raw.shape[1])

    # Normalize column names
    df = df_raw.rename(columns={c: COLUMN_RENAME_MAP.get(c.strip(), c.strip().lower().replace(" ", "_")) for c in df_raw.columns})
    # Drop FN/FP if present (dataset artifact columns if any, keep core features)
    for extra in ["fn", "fp"]:
        if extra in df.columns:
            df = df.drop(columns=[extra])

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing expected columns after normalization: {missing_cols}")

    # Missing value analysis
    missing_summary = {col: int(df[col].isna().sum()) for col in df.columns}
    total_missing = sum(missing_summary.values())

    # Duplicate detection (recorded in quality report; preserved with flag because UCI telecom records can share identical usage profiles)
    exact_duplicates = int(df.duplicated().sum())
    df["is_exact_duplicate_profile"] = df.duplicated(keep="first").astype(int)

    # Validation & range checks
    validation_checks = {
        "non_negative_call_failure": bool((df["call_failure"] >= 0).all()),
        "binary_complains": bool(df["complains"].isin([0, 1]).all()),
        "positive_subscription_length": bool((df["subscription_length"] > 0).all()),
        "valid_charge_amount_0_to_10": bool(df["charge_amount"].between(0, 10).all()),
        "non_negative_seconds_of_use": bool((df["seconds_of_use"] >= 0).all()),
        "valid_age_15_to_100": bool(df["age"].between(15, 100).all()),
        "binary_churn_target": bool(df["churn"].isin([0, 1]).all()),
    }

    # Outlier profiling
    numeric_cols = [
        "call_failure",
        "subscription_length",
        "charge_amount",
        "seconds_of_use",
        "frequency_of_use",
        "frequency_of_sms",
        "distinct_called_numbers",
        "age",
        "customer_value",
    ]
    outlier_report = {col: _detect_outliers_iqr(df[col]) for col in numeric_cols}

    # Feature engineering
    df["customer_id"] = [f"CUST-{i+1:05d}" for i in range(len(df))]
    df["data_source"] = "UCI_IRANIAN_CHURN"
    df["avg_call_duration_sec"] = np.where(
        df["frequency_of_use"] > 0,
        np.round(df["seconds_of_use"] / df["frequency_of_use"], 2),
        0.0,
    )
    df["sms_to_call_ratio"] = np.where(
        df["frequency_of_use"] > 0,
        np.round(df["frequency_of_sms"] / df["frequency_of_use"], 4),
        0.0,
    )
    df["monthly_avg_seconds"] = np.round(df["seconds_of_use"] / np.maximum(df["subscription_length"], 1), 2)
    df["monthly_avg_value"] = np.round(df["customer_value"] / np.maximum(df["subscription_length"], 1), 2)
    df["call_failure_rate"] = np.where(
        df["frequency_of_use"] > 0,
        np.round(df["call_failure"] / df["frequency_of_use"], 4),
        0.0,
    )
    df["engagement_score"] = np.round(
        (
            (df["seconds_of_use"] / max(df["seconds_of_use"].max(), 1)) * 0.35
            + (df["frequency_of_use"] / max(df["frequency_of_use"].max(), 1)) * 0.25
            + (df["distinct_called_numbers"] / max(df["distinct_called_numbers"].max(), 1)) * 0.20
            + (df["subscription_length"] / max(df["subscription_length"].max(), 1)) * 0.20
        ) * 100,
        2,
    )

    # Categorical human-readable labels
    df["tariff_plan_label"] = df["tariff_plan"].map({1: "Pay-As-You-Go", 2: "Contractual"}).fillna("Unknown")
    df["status_label"] = df["status"].map({1: "Active", 2: "Non-Active"}).fillna("Unknown")
    df["tenure_bucket"] = pd.cut(
        df["subscription_length"],
        bins=[0, 12, 24, 36, 120],
        labels=["0-12m", "13-24m", "25-36m", "37m+"],
    ).astype(str)

    # Value tier based on Customer Value quartiles
    df["value_tier"] = pd.qcut(
        df["customer_value"].rank(method="first"),
        q=4,
        labels=["Bronze", "Silver", "Gold", "Platinum"],
    ).astype(str)

    # Save cleaned dataset
    clean_csv_path = processed_dir / "iranian_churn_clean.csv"
    df.to_csv(clean_csv_path, index=False)

    # Build Data Quality & Profiling Report
    churn_rate = float(df["churn"].mean())
    quality_report: Dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_url": UCI_DOWNLOAD_URL,
        "raw_file": str(raw_csv_path),
        "processed_file": str(clean_csv_path),
        "row_count": int(len(df)),
        "raw_row_count": raw_row_count,
        "raw_column_count": raw_col_count,
        "processed_column_count": int(df.shape[1]),
        "total_missing_values": total_missing,
        "missing_by_column": missing_summary,
        "exact_duplicate_profiles": exact_duplicates,
        "duplicate_handling_note": (
            "Exact duplicate feature vectors are retained and flagged via is_exact_duplicate_profile "
            "because the anonymized UCI dataset does not include customer IDs and distinct subscribers "
            "can exhibit identical discretized usage metrics. ML train/test splitting accounts for this."
        ),
        "validation_checks": validation_checks,
        "all_validations_passed": all(validation_checks.values()),
        "churn_distribution": {
            "non_churn_count": int((df["churn"] == 0).sum()),
            "churn_count": int((df["churn"] == 1).sum()),
            "churn_rate_pct": round(churn_rate * 100, 2),
        },
        "outlier_summary_iqr": outlier_report,
        "summary_statistics": json.loads(df[numeric_cols].describe().round(2).to_json()),
    }

    report_path = processed_dir / "data_quality_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(quality_report, f, indent=2)

    return quality_report


if __name__ == "__main__":
    report = run_uci_etl()
    print(f"ETL complete: {report['row_count']} rows, churn rate {report['churn_distribution']['churn_rate_pct']}%")

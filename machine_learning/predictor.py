"""
RETENX Churn Prediction & SHAP Explanation Service.

Provides individual and batch churn probability predictions, risk tiering,
and human-readable SHAP explanations. Also persists scored predictions into
the database.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
import shap
from sqlalchemy.orm import Session

from backend.app.models.tables import ChurnPrediction, Customer, ModelVersion, Subscription
from machine_learning.train import (
    CATEGORICAL_FEATURES,
    FEATURE_BUSINESS_LABELS,
    NUMERIC_FEATURES,
)


def _classify_risk(prob: float) -> str:
    if prob >= 0.70:
        return "Critical"
    if prob >= 0.45:
        return "High"
    if prob >= 0.25:
        return "Medium"
    return "Low"


def _compute_derived_features(payload: Dict[str, Any]) -> Dict[str, Any]:
    freq = max(int(payload.get("frequency_of_use", 0)), 0)
    sec = max(int(payload.get("seconds_of_use", 0)), 0)
    sms = max(int(payload.get("frequency_of_sms", 0)), 0)
    fail = max(int(payload.get("call_failure", 0)), 0)
    sub_len = max(int(payload.get("subscription_length", 1)), 1)
    distinct_num = max(int(payload.get("distinct_called_numbers", 0)), 0)

    avg_call_dur = round(sec / freq, 2) if freq > 0 else 0.0
    sms_ratio = round(sms / freq, 4) if freq > 0 else 0.0
    fail_rate = round(fail / freq, 4) if freq > 0 else 0.0
    eng_score = round(
        (
            min(sec / 17000.0, 1.0) * 0.35
            + min(freq / 250.0, 1.0) * 0.25
            + min(distinct_num / 97.0, 1.0) * 0.20
            + min(sub_len / 47.0, 1.0) * 0.20
        ) * 100,
        2,
    )

    row = dict(payload)
    row["avg_call_duration_sec"] = avg_call_dur
    row["sms_to_call_ratio"] = sms_ratio
    row["call_failure_rate"] = fail_rate
    row["engagement_score"] = eng_score
    return row


class ChurnPredictorService:
    def __init__(self, artifacts_dir: Path = Path("machine_learning/artifacts")):
        self.artifacts_dir = artifacts_dir
        self.model_path = artifacts_dir / "selected_churn_model.joblib"
        self.comparison_path = artifacts_dir / "model_comparison.json"
        self._pipeline = None
        self._explainer = None

    def load(self) -> None:
        if self._pipeline is None:
            if not self.model_path.exists():
                raise FileNotFoundError(f"Trained model not found at {self.model_path}")
            self._pipeline = joblib.load(self.model_path)
            clf = self._pipeline.named_steps["clf"]
            if hasattr(clf, "feature_importances_") or "XGB" in type(clf).__name__:
                self._explainer = shap.TreeExplainer(clf)

    def predict_single(self, customer_features: Dict[str, Any]) -> Dict[str, Any]:
        self.load()
        enriched = _compute_derived_features(customer_features)
        feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
        X = pd.DataFrame([{k: enriched[k] for k in feature_cols}])

        prob = float(self._pipeline.predict_proba(X)[0, 1])
        risk_tier = _classify_risk(prob)

        # Compute SHAP contributions
        prep = self._pipeline.named_steps["prep"]
        X_trans = prep.transform(X)
        feature_names_out = prep.get_feature_names_out()

        if self._explainer is not None:
            sv = self._explainer.shap_values(X_trans)
            if isinstance(sv, list):
                sv = sv[1][0]
            elif getattr(sv, "ndim", 2) == 3:
                sv = sv[0, :, 1]
            else:
                sv = sv[0]
        else:
            # Fallback to coefficient * standardized value for linear model
            clf = self._pipeline.named_steps["clf"]
            sv = clf.coef_[0] * X_trans[0]

        agg: Dict[str, float] = {f: 0.0 for f in feature_cols}
        for idx, fname in enumerate(feature_names_out):
            clean = fname.split("__", 1)[-1]
            for orig in feature_cols:
                if clean == orig or clean.startswith(f"{orig}_"):
                    agg[orig] += float(sv[idx])
                    break

        contributions = []
        for feat, val in agg.items():
            contributions.append({
                "feature": feat,
                "business_label": FEATURE_BUSINESS_LABELS.get(feat, feat),
                "feature_value": enriched[feat],
                "shap_contribution": round(val, 4),
                "direction": "Increases Churn Risk" if val > 0 else "Reduces Churn Risk",
            })
        contributions.sort(key=lambda x: abs(x["shap_contribution"]), reverse=True)

        top_risk = next((c["business_label"] for c in contributions if c["shap_contribution"] > 0), contributions[0]["business_label"])
        business_summary = (
            f"Customer has a {prob*100:.1f}% predicted churn probability ({risk_tier} risk). "
            f"Top risk driver: {top_risk}. Note: SHAP values reflect statistical model associations, not causal proof."
        )

        return {
            "churn_probability": round(prob, 4),
            "churn_probability_pct": round(prob * 100, 2),
            "risk_tier": risk_tier,
            "top_risk_factor": top_risk,
            "contributions": contributions[:10],
            "business_summary": business_summary,
        }


def score_all_customers_to_db(db: Session, artifacts_dir: Path = Path("machine_learning/artifacts")) -> int:
    """Persist model_versions and batch churn_predictions for all customers in DB."""
    comp_path = artifacts_dir / "model_comparison.json"
    model_path = artifacts_dir / "selected_churn_model.joblib"
    if not comp_path.exists() or not model_path.exists():
        return 0

    with open(comp_path, "r", encoding="utf-8") as f:
        comp = json.load(f)

    # Refresh model_versions
    db.query(ChurnPrediction).delete()
    db.query(ModelVersion).delete()
    db.flush()

    selected_model_id = None
    for m in comp["models"]:
        mv = ModelVersion(
            model_name=m["model_name"],
            version="v1.0.0",
            accuracy=m["accuracy"],
            precision=m["precision"],
            recall=m["recall"],
            f1_score=m["f1_score"],
            roc_auc=m["roc_auc"],
            pr_auc=m["pr_auc"],
            is_selected=m["is_selected"],
        )
        db.add(mv)
        db.flush()
        if m["is_selected"]:
            selected_model_id = mv.model_id

    pipeline = joblib.load(model_path)
    customers = db.query(Customer).all()
    subs_map = {s.customer_id: s.monthly_recurring_revenue for s in db.query(Subscription).all()}

    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    rows = []
    for c in customers:
        row = {
            "call_failure": c.call_failure,
            "subscription_length": c.subscription_length,
            "charge_amount": c.charge_amount,
            "seconds_of_use": c.seconds_of_use,
            "frequency_of_use": c.frequency_of_use,
            "frequency_of_sms": c.frequency_of_sms,
            "distinct_called_numbers": c.distinct_called_numbers,
            "age": c.age,
            "customer_value": c.customer_value,
            "avg_call_duration_sec": c.avg_call_duration_sec,
            "sms_to_call_ratio": round(c.frequency_of_sms / max(c.frequency_of_use, 1), 4),
            "call_failure_rate": c.call_failure_rate,
            "engagement_score": c.engagement_score,
            "complains": c.complains,
            "age_group": c.age_group,
            "tariff_plan": c.tariff_plan,
            "status": c.status,
        }
        rows.append((c, row))

    X_df = pd.DataFrame([r[1] for r in rows])[feature_cols]
    probs = pipeline.predict_proba(X_df)[:, 1]

    preds = []
    for (c, _), prob in zip(rows, probs):
        p = float(prob)
        mrr = float(subs_map.get(c.customer_id, 35.0))
        # Expected 6-month revenue at risk = prob * MRR * 6
        rev_at_risk = round(p * mrr * 6.0, 2)
        top_factor = "Customer Complaint Flag" if c.complains == 1 else ("Non-Active Account Status" if c.status == 2 else "Low Usage / Tenure Profile")
        preds.append(
            ChurnPrediction(
                customer_id=c.customer_id,
                model_id=selected_model_id,
                churn_probability=round(p, 4),
                risk_tier=_classify_risk(p),
                expected_revenue_at_risk=rev_at_risk,
                top_risk_factor=top_factor,
            )
        )

    db.bulk_save_objects(preds)
    db.commit()
    return len(preds)

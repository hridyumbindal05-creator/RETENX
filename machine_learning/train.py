"""
RETENX Reproducible Machine Learning Training & Evaluation Pipeline.

Trains, tunes, calibrates, and compares Logistic Regression, Random Forest,
and XGBoost on the cleaned UCI Iranian Churn dataset with strict leakage
prevention, stratified splitting, and SHAP explainability.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

NUMERIC_FEATURES = [
    "call_failure",
    "subscription_length",
    "charge_amount",
    "seconds_of_use",
    "frequency_of_use",
    "frequency_of_sms",
    "distinct_called_numbers",
    "age",
    "customer_value",
    "avg_call_duration_sec",
    "sms_to_call_ratio",
    "call_failure_rate",
    "engagement_score",
]

CATEGORICAL_FEATURES = [
    "complains",
    "age_group",
    "tariff_plan",
    "status",
]

FEATURE_BUSINESS_LABELS = {
    "complains": "Customer Complaint Flag",
    "subscription_length": "Subscription Tenure (Months)",
    "status": "Account Activity Status",
    "seconds_of_use": "Total Call Duration (Seconds)",
    "frequency_of_use": "Call Frequency",
    "call_failure": "Failed Call Count",
    "call_failure_rate": "Call Failure Rate",
    "customer_value": "Customer Value Index",
    "charge_amount": "Charge Tier (0-9)",
    "distinct_called_numbers": "Distinct Contacts Called",
    "frequency_of_sms": "SMS Frequency",
    "tariff_plan": "Tariff Plan Type",
    "age": "Subscriber Age",
    "age_group": "Age Group Bracket",
    "avg_call_duration_sec": "Average Call Duration",
    "sms_to_call_ratio": "SMS-to-Call Ratio",
    "engagement_score": "Composite Engagement Score",
}


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )


def _evaluate_model(model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
    y_prob = model.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)
    cm = confusion_matrix(y_test, y_pred)
    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_test, y_prob)), 4),
        "confusion_matrix": cm.tolist(),
        "y_prob": y_prob,
    }


def _save_evaluation_plots(
    results: Dict[str, Dict[str, Any]],
    y_test: pd.Series,
    shap_importance: List[Dict[str, Any]],
    artifacts_dir: Path,
) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")

    # 1. ROC Curves
    fig, ax = plt.subplots(figsize=(7, 5))
    for name, res in results.items():
        fpr, tpr, _ = roc_curve(y_test, res["y_prob"])
        ax.plot(fpr, tpr, lw=2, label=f"{name} (AUC = {res['roc_auc']:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.6)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("RETENX Model Comparison — ROC Curves")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(artifacts_dir / "roc_curves.png", dpi=150)
    plt.close(fig)

    # 2. PR Curves
    fig, ax = plt.subplots(figsize=(7, 5))
    for name, res in results.items():
        prec, rec, _ = precision_recall_curve(y_test, res["y_prob"])
        ax.plot(rec, prec, lw=2, label=f"{name} (PR-AUC = {res['pr_auc']:.4f})")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("RETENX Model Comparison — Precision-Recall Curves")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(artifacts_dir / "pr_curves.png", dpi=150)
    plt.close(fig)

    # 3. Confusion Matrices
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, (name, res) in zip(axes, results.items()):
        cm = np.array(res["confusion_matrix"])
        im = ax.imshow(cm, cmap="Blues")
        ax.set_title(name)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black", fontweight="bold")
    fig.tight_layout()
    fig.savefig(artifacts_dir / "confusion_matrices.png", dpi=150)
    plt.close(fig)

    # 4. Global SHAP Feature Importance
    top_shap = shap_importance[:12][::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    labels = [x["business_label"] for x in top_shap]
    vals = [x["mean_abs_shap"] for x in top_shap]
    ax.barh(labels, vals, color="#0d9488")
    ax.set_xlabel("Mean |SHAP Value| (Impact on Churn Log-Odds)")
    ax.set_title("Global Churn Drivers — SHAP Feature Importance")
    fig.tight_layout()
    fig.savefig(artifacts_dir / "feature_importance_shap.png", dpi=150)
    plt.close(fig)


def train_and_evaluate_models(
    clean_csv_path: Path = Path("data/processed/iranian_churn_clean.csv"),
    artifacts_dir: Path = Path("machine_learning/artifacts"),
    random_state: int = 42,
) -> Dict[str, Any]:
    """Train Logistic Regression, Random Forest, and XGBoost; evaluate & persist best model."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(clean_csv_path)

    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    X = df[feature_cols].copy()
    y = df["churn"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=random_state
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
    pos_count = int((y_train == 1).sum())
    neg_count = int((y_train == 0).sum())
    scale_pos_weight = round(neg_count / max(pos_count, 1), 2)

    # 1. Logistic Regression
    lr_pipe = Pipeline([
        ("prep", _build_preprocessor()),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state)),
    ])
    lr_grid = GridSearchCV(lr_pipe, {"clf__C": [0.1, 1.0, 5.0]}, cv=cv, scoring="roc_auc", n_jobs=-1)
    lr_grid.fit(X_train, y_train)
    best_lr = lr_grid.best_estimator_

    # 2. Random Forest
    rf_pipe = Pipeline([
        ("prep", _build_preprocessor()),
        ("clf", RandomForestClassifier(class_weight="balanced", random_state=random_state, n_jobs=-1)),
    ])
    rf_grid = GridSearchCV(
        rf_pipe,
        {"clf__n_estimators": [150, 250], "clf__max_depth": [8, 12, None]},
        cv=cv,
        scoring="roc_auc",
        n_jobs=-1,
    )
    rf_grid.fit(X_train, y_train)
    best_rf = rf_grid.best_estimator_

    # 3. XGBoost
    xgb_pipe = Pipeline([
        ("prep", _build_preprocessor()),
        ("clf", XGBClassifier(
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=random_state,
            n_jobs=-1,
        )),
    ])
    xgb_grid = GridSearchCV(
        xgb_pipe,
        {
            "clf__n_estimators": [150, 250],
            "clf__max_depth": [4, 6],
            "clf__learning_rate": [0.05, 0.1],
        },
        cv=cv,
        scoring="roc_auc",
        n_jobs=-1,
    )
    xgb_grid.fit(X_train, y_train)
    best_xgb = xgb_grid.best_estimator_

    models = {
        "Logistic Regression": (best_lr, lr_grid.best_params_, lr_grid.best_score_),
        "Random Forest": (best_rf, rf_grid.best_params_, rf_grid.best_score_),
        "XGBoost": (best_xgb, xgb_grid.best_params_, xgb_grid.best_score_),
    }

    eval_results: Dict[str, Dict[str, Any]] = {}
    for name, (est, params, cv_auc) in models.items():
        metrics = _evaluate_model(est, X_test, y_test)
        metrics["cv_roc_auc"] = round(float(cv_auc), 4)
        metrics["best_params"] = {k.replace("clf__", ""): v for k, v in params.items()}
        eval_results[name] = metrics

    # Select final model based on composite ROC-AUC (60%) + PR-AUC (40%)
    best_model_name = max(
        eval_results.keys(),
        key=lambda k: 0.6 * eval_results[k]["roc_auc"] + 0.4 * eval_results[k]["pr_auc"],
    )
    selected_pipeline = models[best_model_name][0]

    # Compute Global SHAP Importance on test set using TreeExplainer / LinearExplainer
    prep = selected_pipeline.named_steps["prep"]
    clf = selected_pipeline.named_steps["clf"]
    X_test_trans = prep.transform(X_test)
    feature_names_out = prep.get_feature_names_out()

    if best_model_name in ("XGBoost", "Random Forest"):
        explainer = shap.TreeExplainer(clf)
        shap_vals = explainer.shap_values(X_test_trans)
        if isinstance(shap_vals, list):
            shap_vals = shap_vals[1]
        elif getattr(shap_vals, "ndim", 2) == 3:
            shap_vals = shap_vals[:, :, 1]
    else:
        explainer = shap.LinearExplainer(clf, prep.transform(X_train))
        shap_vals = explainer.shap_values(X_test_trans)

    # Aggregate one-hot encoded SHAP values back to original feature names
    raw_to_indices: Dict[str, List[int]] = {f: [] for f in feature_cols}
    for idx, fname in enumerate(feature_names_out):
        clean_name = fname.split("__", 1)[-1]
        matched = False
        for orig in feature_cols:
            if clean_name == orig or clean_name.startswith(f"{orig}_"):
                raw_to_indices[orig].append(idx)
                matched = True
                break
        if not matched:
            raw_to_indices.setdefault(clean_name, []).append(idx)

    shap_importance = []
    for feat, idxs in raw_to_indices.items():
        if not idxs:
            continue
        agg_shap = shap_vals[:, idxs].sum(axis=1)
        mean_abs = float(np.mean(np.abs(agg_shap)))
        shap_importance.append({
            "feature": feat,
            "business_label": FEATURE_BUSINESS_LABELS.get(feat, feat),
            "mean_abs_shap": round(mean_abs, 4),
        })
    shap_importance.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

    # Save plots before stripping y_prob
    _save_evaluation_plots(eval_results, y_test, shap_importance, artifacts_dir)

    comparison_records = []
    for name, res in eval_results.items():
        rec = {k: v for k, v in res.items() if k != "y_prob"}
        rec["model_name"] = name
        rec["is_selected"] = (name == best_model_name)
        comparison_records.append(rec)

    comparison_df = pd.DataFrame([
        {
            "model_name": r["model_name"],
            "is_selected": r["is_selected"],
            "cv_roc_auc": r["cv_roc_auc"],
            "accuracy": r["accuracy"],
            "precision": r["precision"],
            "recall": r["recall"],
            "f1_score": r["f1_score"],
            "roc_auc": r["roc_auc"],
            "pr_auc": r["pr_auc"],
            "brier_score": r["brier_score"],
        }
        for r in comparison_records
    ])
    comparison_df.to_csv(artifacts_dir / "model_comparison.csv", index=False)

    summary_payload = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "selected_model": best_model_name,
        "selection_criterion": "0.60 * ROC-AUC + 0.40 * PR-AUC on stratified 20% holdout test set",
        "models": comparison_records,
        "global_shap_importance": shap_importance,
        "causal_disclaimer": (
            "SHAP values quantify statistical feature contributions to model predictions, "
            "not proven causal effects. Retention interventions should be validated via A/B testing."
        ),
    }
    with open(artifacts_dir / "model_comparison.json", "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2)

    # Persist selected model & all 3 models
    joblib.dump(selected_pipeline, artifacts_dir / "selected_churn_model.joblib")
    joblib.dump(best_lr, artifacts_dir / "logistic_regression.joblib")
    joblib.dump(best_rf, artifacts_dir / "random_forest.joblib")
    joblib.dump(best_xgb, artifacts_dir / "xgboost.joblib")

    return summary_payload


if __name__ == "__main__":
    summary = train_and_evaluate_models()
    print(f"Training complete. Selected model: {summary['selected_model']}")
    for m in summary["models"]:
        print(f"  - {m['model_name']}: ROC-AUC={m['roc_auc']}, PR-AUC={m['pr_auc']}, F1={m['f1_score']}")

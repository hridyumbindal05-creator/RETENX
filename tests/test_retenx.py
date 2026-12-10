"""
RETENX Comprehensive Automated Test Suite.

Covers:
1. ETL Pipeline & Data Quality Report
2. Database Integrity (17 tables, 3,150 customers, 105,000+ transactions)
3. Authentication (Register, Login, Demo, Protected Route)
4. User Data Isolation (Scenarios & Uploaded Customers)
5. Business KPI & Analytics Endpoints
6. Machine Learning Predictions & SHAP Explanations
7. SciPy MILP Budget Optimization & 3-Strategy Comparison
8. Offline RETENX AI Assistant
9. Downloadable Reports (PDF, Excel, CSV)
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.models.tables import Customer, Transaction, ChurnPrediction
from optimization.engine import SimulationParams, optimize_retention_allocation


client = TestClient(app)


def _get_demo_headers() -> dict:
    resp = client.post("/api/auth/demo")
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_etl_artifacts_exist():
    clean_csv = Path("data/processed/iranian_churn_clean.csv")
    qr_json = Path("data/processed/data_quality_report.json")
    assert clean_csv.exists()
    assert qr_json.exists()
    with open(qr_json, "r", encoding="utf-8") as f:
        qr = json.load(f)
    assert qr["row_count"] == 3150
    assert qr["all_validations_passed"] is True


def test_database_integrity():
    with SessionLocal() as db:
        assert db.query(Customer).count() >= 3150
        assert db.query(Transaction).count() >= 100000
        assert db.query(ChurnPrediction).count() >= 3150


def test_auth_and_user_isolation():
    # Unauthenticated access must fail
    unauth = client.get("/api/analytics/overview")
    assert unauth.status_code == 401

    # Register two separate users
    u1_email = "isolation_test_1@retenx.ai"
    u2_email = "isolation_test_2@retenx.ai"
    client.post("/api/auth/register", json={"email": u1_email, "full_name": "User One", "password": "Password123!"})
    client.post("/api/auth/register", json={"email": u2_email, "full_name": "User Two", "password": "Password123!"})

    t1 = client.post("/api/auth/login", json={"email": u1_email, "password": "Password123!"}).json()["access_token"]
    t2 = client.post("/api/auth/login", json={"email": u2_email, "password": "Password123!"}).json()["access_token"]

    # User 1 saves a scenario
    sim_resp = client.post(
        "/api/optimization/simulate",
        headers={"Authorization": f"Bearer {t1}"},
        json={"scenario_name": "U1 Private Scenario", "budget": 10000, "save_scenario": True},
    )
    assert sim_resp.status_code == 200

    # User 2 should NOT see User 1's private scenario
    u2_scenarios = client.get("/api/optimization/scenarios", headers={"Authorization": f"Bearer {t2}"}).json()
    assert all(s["scenario_name"] != "U1 Private Scenario" for s in u2_scenarios)


def test_analytics_endpoints():
    headers = _get_demo_headers()

    ov = client.get("/api/analytics/overview", headers=headers)
    assert ov.status_code == 200
    kpis = ov.json()["kpis"]
    assert kpis["total_customers"] >= 3150
    assert 0 < kpis["churn_rate_pct"] < 100
    assert kpis["monthly_recurring_revenue"] > 0

    custs = client.get("/api/analytics/customers?page=1&page_size=10", headers=headers)
    assert custs.status_code == 200
    assert len(custs.json()["items"]) == 10

    rev = client.get("/api/analytics/revenue", headers=headers)
    assert rev.status_code == 200
    assert len(rev.json()["monthly_revenue_trend"]) >= 12
    assert len(rev.json()["forecasts"]) == 6

    cmp = client.get("/api/analytics/campaigns", headers=headers)
    assert cmp.status_code == 200
    assert len(cmp.json()["campaigns"]) == 4


def test_ml_prediction_and_shap():
    headers = _get_demo_headers()

    models_resp = client.get("/api/ml/models", headers=headers)
    assert models_resp.status_code == 200
    assert len(models_resp.json()["models"]) == 3

    pred_resp = client.post(
        "/api/ml/predict",
        headers=headers,
        json={
            "call_failure": 5,
            "complains": 1,
            "subscription_length": 10,
            "charge_amount": 1,
            "seconds_of_use": 1200,
            "frequency_of_use": 20,
            "frequency_of_sms": 5,
            "distinct_called_numbers": 8,
            "age_group": 3,
            "tariff_plan": 1,
            "status": 1,
            "age": 30,
            "customer_value": 150.0,
        },
    )
    assert pred_resp.status_code == 200
    data = pred_resp.json()
    assert 0.0 <= data["churn_probability"] <= 1.0
    assert len(data["contributions"]) > 0
    assert "top_risk_factor" in data


def test_optimization_engine_unit_and_api():
    sample_custs = [
        {"customer_id": f"C-{i}", "churn_probability": 0.75, "mrr": 80.0, "value_tier": "Platinum", "risk_tier": "Critical"}
        for i in range(20)
    ]
    res = optimize_retention_allocation(
        sample_custs,
        SimulationParams(budget=250.0, cost_per_customer=25.0, targeting_threshold=0.5, assumed_success_rate=0.4),
    )
    assert res["customers_targeted"] == 10
    assert res["campaign_expenditure"] == 250.0
    assert res["expected_revenue_recovered"] > 0

    headers = _get_demo_headers()
    cmp_resp = client.get("/api/optimization/compare?budget=15000", headers=headers)
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.json()["strategies"]) == 3
    assert len(cmp_resp.json()["sensitivity_analysis"]) == 5


def test_offline_ai_assistant():
    headers = _get_demo_headers()
    resp = client.post(
        "/api/ai/ask",
        headers=headers,
        json={"question": "Which customer segments generate the most revenue?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "answer" in body and len(body["answer"]) > 20
    assert body["grounded_snapshot"]["total_customers"] >= 3150


def test_export_reports():
    headers = _get_demo_headers()
    for fmt in ["pdf", "xlsx", "csv"]:
        resp = client.get(f"/api/reports/export/{fmt}", headers=headers)
        assert resp.status_code == 200
        assert len(resp.content) > 500

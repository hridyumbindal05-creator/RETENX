"""Measured Performance Benchmarks for RETENX."""

from __future__ import annotations

import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app


def run_benchmarks() -> dict:
    client = TestClient(app)
    token = client.post("/api/auth/demo").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    timings = {}

    for name, method, path, payload in [
        ("health_check_ms", "GET", "/api/health", None),
        ("executive_overview_ms", "GET", "/api/analytics/overview", None),
        ("customer_360_page_ms", "GET", "/api/analytics/customers?page=1&page_size=25", None),
        ("revenue_105k_aggregation_ms", "GET", "/api/analytics/revenue", None),
        ("single_predict_shap_ms", "POST", "/api/ml/predict", {
            "call_failure": 3, "complains": 1, "subscription_length": 14, "charge_amount": 2,
            "seconds_of_use": 2400, "frequency_of_use": 42, "frequency_of_sms": 18,
            "distinct_called_numbers": 15, "age_group": 3, "tariff_plan": 1,
            "status": 1, "age": 34, "customer_value": 320.0,
        }),
        ("milp_optimization_ms", "POST", "/api/optimization/simulate", {
            "scenario_name": "Benchmark", "budget": 15000, "save_scenario": False,
        }),
        ("offline_ai_assistant_ms", "POST", "/api/ai/ask", {
            "question": "How much revenue is potentially at risk?",
        }),
    ]:
        t0 = time.perf_counter()
        if method == "GET":
            r = client.get(path, headers=headers)
        else:
            r = client.post(path, headers=headers, json=payload)
        assert r.status_code == 200, f"{name} failed: {r.status_code}"
        timings[name] = round((time.perf_counter() - t0) * 1000, 2)

    out_path = Path("benchmarks/benchmark_results.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(timings, f, indent=2)
    return timings


if __name__ == "__main__":
    print(json.dumps(run_benchmarks(), indent=2))

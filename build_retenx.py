"""
RETENX Master One-Command Automation Script (build_retenx.py).

Idempotently executes:
1. ETL & UCI Iranian Churn dataset acquisition
2. Deterministic synthetic dataset generation (100,000+ transactions)
3. Database schema initialization & seeding
4. ML training (LR, RF, XGBoost) + SHAP explainability + batch DB scoring
5. Power BI Star Schema & Excel workbook export
6. Automated Pytest suite
7. Frontend npm install & production build (if Node/npm available)
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


def run_step(label: str, cmd: list[str], cwd: Path = PROJECT_ROOT) -> None:
    print(f"\n=== [{label}] ===")
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=str(cwd), check=False)
    elapsed = time.perf_counter() - t0
    if res.returncode != 0:
        raise RuntimeError(f"Step '{label}' failed with exit code {res.returncode}")
    print(f"--- Completed [{label}] in {elapsed:.2f}s ---")


def main() -> None:
    py = sys.executable

    run_step("1. UCI Dataset ETL", [py, "-m", "analytics.etl"])
    run_step("2. Synthetic Transactional Data", [py, "-m", "analytics.synthetic_data"])
    run_step("3. Database Init & Seed", [py, "-m", "database.seed"])
    run_step("4. ML Training & SHAP", [py, "-m", "machine_learning.train"])
    run_step(
        "5. Batch Score Customers to DB",
        [
            py, "-c",
            "from backend.app.core.database import SessionLocal; "
            "from machine_learning.predictor import score_all_customers_to_db; "
            "db = SessionLocal(); print('Scored:', score_all_customers_to_db(db)); db.close()",
        ],
    )
    run_step("6. Power BI Star Schema Export", [py, "-m", "power_bi.export_powerbi_kit"])
    run_step("7. Backend Pytest Suite", [py, "-m", "pytest", "-v", "tests/test_retenx.py"])

    frontend_dir = PROJECT_ROOT / "frontend"
    if (frontend_dir / "package.json").exists():
        npm_cmd = "npm.cmd" if sys.platform.startswith("win") else "npm"
        if not (frontend_dir / "node_modules").exists():
            run_step("8a. Frontend Dependencies", [npm_cmd, "install"], cwd=frontend_dir)
        run_step("8b. Frontend Production Build", [npm_cmd, "run", "build"], cwd=frontend_dir)

    print("\nRETENX build & verification completed successfully.")


if __name__ == "__main__":
    main()

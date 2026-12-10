# RETENX — AI-Powered Customer Intelligence & Revenue Optimization Platform

[![CI](https://github.com/hridyumbindal05-creator/RETENX/actions/workflows/ci.yml/badge.svg)](https://github.com/hridyumbindal05-creator/RETENX/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.166-009688)
![React](https://img.shields.io/badge/React-18-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6)
![License](https://img.shields.io/badge/License-MIT-green)

**RETENX** is an enterprise-style Customer Intelligence, Predictive Churn Analytics, Explainable AI (SHAP), and Constrained Revenue Optimization decision-support platform designed for Data Analysts, Business Analysts, BI Developers, and Product/Operations Analysts.

---

## Business Problem & Objectives
Subscription and telecom businesses lose recurring revenue when high-value customers churn silently. **RETENX** bridges predictive modeling and financial decision-making by:
- Profiling **3,150 real subscriber observations** (UCI Iranian Churn Dataset) alongside **192,634 deterministic synthetic records** (including **105,000 transactions**) to demonstrate enterprise-scale SQL & BI analytics.
- Explaining individual and global churn risk drivers using **SHAP** while clearly separating statistical associations from causal claims.
- Optimizing fixed retention budgets using **SciPy Mixed-Integer Linear Programming (MILP)** across Conservative, Balanced, and Aggressive strategies.
- Grounding natural-language executive Q&A in live database metrics via **RETENX AI** (Google Gemini API + deterministic offline SQL assistant fallback).

---

## Key Features
- **Executive Overview:** Dynamic KPIs (Total/Active Customers, Churn/Retention Rate, Active MRR, ARPU, CLV, 6M Expected Revenue at Risk, High-Risk Count, Retention Opportunity) with interactive Value Tier and Tariff Plan filters.
- **Customer Intelligence:** Searchable, paginated Customer 360 table, Value Tier segmentation, Tenure Cohort retention analysis, and click-to-inspect SHAP explanations.
- **Machine Learning & Explainable AI:** Reproducible comparison of Logistic Regression, Random Forest, and XGBoost with ROC-AUC, PR-AUC, F1, Brier score, confusion matrices, and SHAP attribution.
- **Revenue Intelligence:** 24-month transactional revenue trends (105,000+ records), segment MRR breakdown, and 6-month churn-adjusted MRR forecasting.
- **Retention Strategy Simulator:** Interactive SciPy MILP optimizer with budget, threshold, cost/customer, assumed success rate, discount %, horizon controls, 3-strategy comparison, and sensitivity analysis.
- **Campaign Analytics:** Campaign spend, response rate, and simulated ROI tracking.
- **RETENX AI Assistant:** Grounded business Q&A with Gemini API support and automatic offline SQL analytical fallback.
- **Power BI & Executive Exports:** Star Schema CSVs, 22 DAX measures, Power Query M scripts, multi-sheet Excel workbook, and downloadable PDF/Excel/CSV reports.

---

## Technology Stack
- **Data Analytics & ETL:** Python, Pandas, NumPy, SciPy, Advanced SQL (26 production queries), OpenPyXL, ReportLab
- **Database:** PostgreSQL DDL + SQLAlchemy 2.0 + Alembic + SQLite local fallback (17 normalized tables)
- **Business Intelligence:** Power BI Star Schema, 22 DAX measures, Power Query M scripts, Excel Analytical Workbook
- **Machine Learning & XAI:** Scikit-learn, XGBoost, Logistic Regression, Random Forest, SHAP, Joblib
- **Optimization:** SciPy `milp` (Constrained 0-1 Knapsack Budget Allocation)
- **Generative AI:** Google Gemini API + Offline Deterministic SQL Analytical Assistant
- **Backend:** FastAPI, Pydantic v2, Uvicorn, PyJWT, Bcrypt
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React
- **Testing & DevOps:** Pytest, GitHub Actions CI, Docker & Docker Compose

---

## System Architecture
```mermaid
flowchart LR
    UCI["UCI Iranian Churn Dataset (3,150 rows)"] --> ETL["ETL & Feature Engineering (analytics/etl.py)"]
    SYN["Deterministic Synthetic Generator (192k+ rows)"] --> DB[("PostgreSQL / SQLite DB (17 Tables)")]
    ETL --> DB
    ETL --> ML["ML Pipeline: LR, RF, XGBoost + SHAP"]
    ML --> DB
    DB --> API["FastAPI REST Backend + JWT Auth"]
    ML --> API
    OPT["SciPy MILP Optimizer"] --> API
    AI["RETENX AI (Gemini + Offline SQL Fallback)"] --> API
    API --> UI["React + TypeScript + Recharts UI"]
    DB --> PBI["Power BI Star Schema & Excel Kit"]
```

---

## Measured Machine Learning Evaluation Results
Evaluated on a stratified 20% holdout test set (630 test / 2,520 train rows) from the UCI Iranian Churn Dataset:

| Model | CV ROC-AUC | Test Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score | Selected |
|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.9361 | 83.33% | 48.31% | 86.87% | 62.09% | 0.9300 | 0.7701 | 0.1072 | No |
| Random Forest | 0.9869 | 96.03% | 83.64% | 92.93% | 88.04% | 0.9874 | 0.9365 | 0.0340 | No |
| **XGBoost** | **0.9885** | **96.19%** | **83.78%** | **93.94%** | **88.57%** | **0.9922** | **0.9629** | **0.0289** | **Yes** |

### Evaluation Plots
![ROC Curves](machine_learning/artifacts/roc_curves.png)
![SHAP Feature Importance](machine_learning/artifacts/feature_importance_shap.png)

---

## Automated Test Results & Measured Benchmarks
- **Pytest Suite (`tests/test_retenx.py`):** **9 / 9 passed** in `9.99s` (covering health, ETL artifacts, DB integrity, JWT auth & user isolation, analytics endpoints, ML + SHAP, SciPy MILP optimization, offline AI assistant, and PDF/XLSX/CSV exports).
- **Frontend Production Build (`tsc -b && vite build`):** Built cleanly in `6.56s`.
- **Measured API & Engine Latency (`benchmarks/benchmark_results.json`):**
  - Health Check: `12.17 ms`
  - Executive Overview KPIs: `173.04 ms`
  - Customer 360 Paginated Query: `17.98 ms`
  - 105k-Row Revenue Aggregation: `61.12 ms`
  - Single Customer Prediction + SHAP: `824.88 ms`
  - SciPy MILP Optimization: `33.07 ms`
  - Offline AI Assistant: `24.41 ms`

---

## Quick Start & Demo Instructions

### One-Command Full Build
```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python build_retenx.py
```

### Start Application
```powershell
# Windows
.\start.ps1
```
```bash
# Linux / macOS
chmod +x start.sh && ./start.sh
```
- **Frontend URL:** `http://localhost:5173`
- **Backend API Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Demo Access:** Click **1-Click Demo Access** on the landing page (or sign in with `demo@retenx.ai` / `RetenxDemo2026!`).

---

## Power BI Setup
See [power_bi/POWER_BI_SETUP_GUIDE.md](power_bi/POWER_BI_SETUP_GUIDE.md) for Star Schema relationships, Power Query M scripts (`power_bi/m_scripts/transform_queries.m`), 22 DAX measures (`power_bi/dax/measures.dax`), and the multi-sheet Excel workbook (`power_bi/RETENX_Executive_Analytics_Workbook.xlsx`).

---

## Limitations & Disclaimers
- Subscriber records come from the public UCI Iranian Churn dataset (3,150 rows, single telecom operator).
- Transactional history (105,000 rows), MRR, subscriptions, and campaign ROI are deterministic synthetic data (`SYNTHETIC_DEMO`) for analytical demonstration.
- SHAP feature attributions measure statistical model contributions, not causal treatment effects; retention intervention effectiveness in the Strategy Simulator is an explicit user-configurable assumption.

---

## Author
**Hridyum Bindal**  
B.Tech — Electronics and Communication Engineering  
Thapar Institute of Engineering & Technology  
GitHub: [https://github.com/hridyumbindal05-creator](https://github.com/hridyumbindal05-creator)

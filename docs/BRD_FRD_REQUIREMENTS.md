# Business & Functional Requirements Document (BRD / FRD) — RETENX

## 1. Business Problem Statement
Subscription and telecom businesses face compounding revenue erosion when high-value customers churn silently without proactive intervention. Traditional reporting only surfaces lagging churn rates after cancellation, lacking individual risk attribution, financial exposure quantification, and mathematically optimal budget allocation for retention campaigns.

## 2. Project Scope
**RETENX** is an integrated Customer Intelligence & Revenue Optimization decision-support platform combining:
- Automated ETL & data quality profiling on the UCI Iranian Churn dataset (3,150 real observations).
- Deterministic synthetic transactional & subscription data generation (192,634 total records, including 105,000 transactions) for enterprise-scale SQL and BI analytics.
- 17-table normalized relational database (PostgreSQL DDL + SQLite local fallback).
- Predictive churn modeling (Logistic Regression, Random Forest, XGBoost) with SHAP explainability.
- Constrained retention budget optimization via SciPy Mixed-Integer Linear Programming (MILP).
- Grounded AI business assistant (**RETENX AI**) with Gemini API + deterministic offline SQL fallback.
- Executive React + TypeScript SaaS dashboard, Power BI Star Schema kit, and downloadable PDF/Excel/CSV reports.

## 3. Stakeholder Analysis
| Stakeholder | Primary Need | Key RETENX Module |
|---|---|---|
| VP of Revenue / CFO | Quantify MRR at risk, ROI of retention spend, 6-month revenue forecast | Executive Overview, Revenue Analytics, Strategy Simulator |
| Head of Customer Success | Identify high-risk accounts and root risk drivers before cancellation | Customer Intelligence, Explainable AI |
| Marketing / Retention Ops | Allocate fixed campaign budgets to maximize retained CLV | Strategy Simulator, Campaign Analytics |
| Data / BI Analysts | Auditable SQL queries, Star Schema, DAX measures, exportable reports | SQL Library, Power BI Kit, Reports & Upload |

## 4. Functional Requirements (FR) & User Stories
- **FR-01 (Authentication & Isolation):** Users can register, sign in with JWT sessions, or use 1-Click Demo Access; uploaded customer cohorts and saved simulation scenarios are isolated per `user_id`.
- **FR-02 (Executive KPIs):** System dynamically computes Total Customers, Active Customers, Churn Rate, Retention Rate, MRR, ARPU, CLV, Revenue at Risk, and High-Risk Customers with interactive segment/plan filters.
- **FR-03 (Churn Prediction & XAI):** Analysts can score individual or batch subscribers and inspect SHAP feature contributions in business language.
- **FR-04 (MILP Optimization):** Users can adjust budget, targeting threshold, cost per customer, assumed success rate, discount %, and horizon, and compare Conservative, Balanced, and Aggressive strategies.
- **FR-05 (RETENX AI):** Users can ask natural-language business questions grounded in live database queries, even without an external Gemini API key.
- **FR-06 (Export & BI):** Users can export PDF, Excel, and CSV reports and import Power BI Star Schema tables.

## 5. User Acceptance Testing (UAT) Checklist
- [x] Demo login & JWT authentication returns valid bearer token.
- [x] Executive Overview KPIs update dynamically when filtering by Value Tier or Tariff Plan.
- [x] Customer 360 table supports search, filtering, pagination, and SHAP inspection modal.
- [x] Live Churn Predictor returns probability, risk tier, and SHAP attribution bars.
- [x] Strategy Simulator executes SciPy MILP optimization and persists user-isolated scenarios.
- [x] RETENX AI answers questions offline using live database metrics.
- [x] PDF, Excel, and CSV reports download cleanly with HTTP 200.

## 6. Risk Assessment & Mitigations
- **Causal Misinterpretation Risk:** *Mitigation:* Explicit UI and report disclaimers clarify that churn probabilities and SHAP values represent statistical associations, not causal treatment effects; campaign effectiveness is modeled via explicit user-configurable assumptions.
- **Synthetic vs Real Data Confusion:** *Mitigation:* All synthetic transactional, subscription, and campaign records are tagged `SYNTHETIC_DEMO` in the database and UI.
- **API Dependency Risk:** *Mitigation:* Offline deterministic SQL assistant activates automatically when `GEMINI_API_KEY` is unset.

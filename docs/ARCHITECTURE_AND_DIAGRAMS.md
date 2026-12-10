# RETENX System Architecture & Entity-Relationship Diagrams

## 1. System Architecture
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

## 2. Database Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    USERS ||--o{ BUSINESS_SCENARIOS : owns
    USERS ||--o{ AUDIT_LOGS : generates
    CUSTOMER_SEGMENTS ||--o{ CUSTOMERS : classifies
    CUSTOMERS ||--o{ SUBSCRIPTIONS : holds
    SUBSCRIPTION_PLANS ||--o{ SUBSCRIPTIONS : defines
    SUBSCRIPTIONS ||--o{ TRANSACTIONS : bills
    TRANSACTIONS ||--o{ PAYMENTS : settles
    CUSTOMERS ||--o{ SUPPORT_TICKETS : opens
    CUSTOMERS ||--o{ CUSTOMER_INTERACTIONS : logs
    CUSTOMERS ||--o{ CHURN_PREDICTIONS : receives
    MODEL_VERSIONS ||--o{ CHURN_PREDICTIONS : scores
    RETENTION_CAMPAIGNS ||--o{ CAMPAIGN_RESULTS : tracks
    CUSTOMERS ||--o{ CAMPAIGN_RESULTS : targeted_in
```

## 3. Business Decision Process Flow
```mermaid
flowchart TD
    A["Ingest & Profile Customer Data"] --> B["Predict Churn Probability (XGBoost)"]
    B --> C["Explain Top Risk Drivers (SHAP)"]
    C --> D["Quantify 6M Expected Revenue at Risk"]
    D --> E["Optimize Retention Budget (SciPy MILP)"]
    E --> F["Execute Targeted Outreach & Export Reports"]
```

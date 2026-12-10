-- RETENX PostgreSQL Relational Schema (17 Tables + Analytical Views)
-- Note: SQLAlchemy ORM in backend/app/models/tables.py mirrors this schema
-- for both PostgreSQL and SQLite fallback.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'analyst',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS customer_segments (
    segment_id SERIAL PRIMARY KEY,
    segment_name VARCHAR(80) UNIQUE NOT NULL,
    description TEXT NOT NULL,
    value_tier VARCHAR(30) NOT NULL,
    min_score DOUBLE PRECISION DEFAULT 0.0,
    max_score DOUBLE PRECISION DEFAULT 100.0
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    owner_user_id INTEGER REFERENCES users(id),
    segment_id INTEGER REFERENCES customer_segments(segment_id),
    age INTEGER NOT NULL,
    age_group INTEGER NOT NULL,
    tariff_plan INTEGER NOT NULL,
    tariff_plan_label VARCHAR(40) NOT NULL,
    status INTEGER NOT NULL,
    status_label VARCHAR(40) NOT NULL,
    subscription_length INTEGER NOT NULL,
    tenure_bucket VARCHAR(20) NOT NULL,
    charge_amount INTEGER NOT NULL,
    call_failure INTEGER NOT NULL,
    complains INTEGER NOT NULL,
    seconds_of_use INTEGER NOT NULL,
    frequency_of_use INTEGER NOT NULL,
    frequency_of_sms INTEGER NOT NULL,
    distinct_called_numbers INTEGER NOT NULL,
    customer_value DOUBLE PRECISION NOT NULL,
    value_tier VARCHAR(20) NOT NULL,
    engagement_score DOUBLE PRECISION NOT NULL,
    avg_call_duration_sec DOUBLE PRECISION DEFAULT 0.0,
    call_failure_rate DOUBLE PRECISION DEFAULT 0.0,
    churn_actual INTEGER NOT NULL CHECK (churn_actual IN (0, 1)),
    data_source VARCHAR(40) NOT NULL DEFAULT 'UCI_IRANIAN_CHURN',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_customers_value_churn ON customers(value_tier, churn_actual);

CREATE TABLE IF NOT EXISTS subscription_plans (
    plan_id INTEGER PRIMARY KEY,
    plan_name VARCHAR(80) UNIQUE NOT NULL,
    billing_cycle VARCHAR(30) NOT NULL,
    monthly_fee DOUBLE PRECISION NOT NULL,
    tier VARCHAR(30) NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
    subscription_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    plan_id INTEGER NOT NULL REFERENCES subscription_plans(plan_id),
    start_date VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL,
    monthly_recurring_revenue DOUBLE PRECISION NOT NULL,
    auto_renew INTEGER DEFAULT 1,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    subscription_id VARCHAR(32) NOT NULL REFERENCES subscriptions(subscription_id),
    transaction_date VARCHAR(20) NOT NULL,
    transaction_type VARCHAR(50) NOT NULL,
    amount DOUBLE PRECISION NOT NULL,
    channel VARCHAR(40) NOT NULL,
    status VARCHAR(30) NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE INDEX IF NOT EXISTS ix_transactions_cust_date ON transactions(customer_id, transaction_date);

CREATE TABLE IF NOT EXISTS payments (
    payment_id VARCHAR(32) PRIMARY KEY,
    transaction_id VARCHAR(32) NOT NULL REFERENCES transactions(transaction_id),
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    payment_date VARCHAR(20) NOT NULL,
    payment_method VARCHAR(40) NOT NULL,
    amount DOUBLE PRECISION NOT NULL,
    payment_status VARCHAR(30) NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE TABLE IF NOT EXISTS customer_interactions (
    interaction_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    interaction_date VARCHAR(20) NOT NULL,
    interaction_type VARCHAR(50) NOT NULL,
    sentiment_score DOUBLE PRECISION NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    created_date VARCHAR(20) NOT NULL,
    category VARCHAR(60) NOT NULL,
    priority VARCHAR(20) NOT NULL,
    resolution_hours DOUBLE PRECISION NOT NULL,
    satisfaction_score INTEGER NOT NULL,
    status VARCHAR(30) NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE TABLE IF NOT EXISTS model_versions (
    model_id SERIAL PRIMARY KEY,
    model_name VARCHAR(80) NOT NULL,
    version VARCHAR(40) NOT NULL,
    accuracy DOUBLE PRECISION NOT NULL,
    precision DOUBLE PRECISION NOT NULL,
    recall DOUBLE PRECISION NOT NULL,
    f1_score DOUBLE PRECISION NOT NULL,
    roc_auc DOUBLE PRECISION NOT NULL,
    pr_auc DOUBLE PRECISION NOT NULL,
    is_selected BOOLEAN NOT NULL DEFAULT FALSE,
    trained_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS churn_predictions (
    prediction_id SERIAL PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    model_id INTEGER REFERENCES model_versions(model_id),
    churn_probability DOUBLE PRECISION NOT NULL,
    risk_tier VARCHAR(20) NOT NULL,
    expected_revenue_at_risk DOUBLE PRECISION NOT NULL,
    top_risk_factor VARCHAR(120) NOT NULL,
    predicted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS retention_campaigns (
    campaign_id VARCHAR(32) PRIMARY KEY,
    campaign_name VARCHAR(120) NOT NULL,
    strategy_type VARCHAR(40) NOT NULL,
    start_date VARCHAR(20) NOT NULL,
    end_date VARCHAR(20) NOT NULL,
    budget DOUBLE PRECISION NOT NULL,
    cost_per_customer DOUBLE PRECISION NOT NULL,
    discount_pct DOUBLE PRECISION NOT NULL,
    target_segment VARCHAR(80) NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE TABLE IF NOT EXISTS campaign_results (
    result_id VARCHAR(32) PRIMARY KEY,
    campaign_id VARCHAR(32) NOT NULL REFERENCES retention_campaigns(campaign_id),
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    offer_cost DOUBLE PRECISION NOT NULL,
    responded INTEGER NOT NULL,
    retained INTEGER NOT NULL,
    simulated_revenue_saved DOUBLE PRECISION NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_DEMO'
);

CREATE TABLE IF NOT EXISTS revenue_forecasts (
    forecast_id SERIAL PRIMARY KEY,
    forecast_month VARCHAR(20) NOT NULL,
    baseline_mrr DOUBLE PRECISION NOT NULL,
    projected_mrr_no_action DOUBLE PRECISION NOT NULL,
    projected_mrr_with_retention DOUBLE PRECISION NOT NULL,
    confidence_low DOUBLE PRECISION NOT NULL,
    confidence_high DOUBLE PRECISION NOT NULL,
    model_method VARCHAR(80) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS business_scenarios (
    scenario_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    scenario_name VARCHAR(120) NOT NULL,
    strategy_type VARCHAR(40) NOT NULL,
    budget DOUBLE PRECISION NOT NULL,
    targeting_threshold DOUBLE PRECISION NOT NULL,
    cost_per_customer DOUBLE PRECISION NOT NULL,
    assumed_success_rate DOUBLE PRECISION NOT NULL,
    discount_pct DOUBLE PRECISION NOT NULL,
    expected_revenue_recovered DOUBLE PRECISION NOT NULL,
    expected_roi_pct DOUBLE PRECISION NOT NULL,
    customers_targeted INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recommendations (
    recommendation_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    category VARCHAR(60) NOT NULL,
    priority VARCHAR(20) NOT NULL,
    title VARCHAR(160) NOT NULL,
    rationale TEXT NOT NULL,
    estimated_impact VARCHAR(120) NOT NULL,
    data_grounding VARCHAR(160) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    action VARCHAR(80) NOT NULL,
    resource VARCHAR(120) NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Analytical Views
CREATE OR REPLACE VIEW vw_customer_360 AS
SELECT
    c.customer_id,
    c.value_tier,
    c.tariff_plan_label,
    c.status_label,
    c.subscription_length,
    c.tenure_bucket,
    c.complains,
    c.customer_value,
    c.engagement_score,
    c.churn_actual,
    s.subscription_id,
    s.monthly_recurring_revenue,
    cp.churn_probability,
    cp.risk_tier,
    cp.expected_revenue_at_risk
FROM customers c
LEFT JOIN subscriptions s ON c.customer_id = s.customer_id
LEFT JOIN churn_predictions cp ON c.customer_id = cp.customer_id;

CREATE OR REPLACE VIEW vw_campaign_roi_summary AS
SELECT
    rc.campaign_id,
    rc.campaign_name,
    rc.strategy_type,
    rc.budget,
    COUNT(cr.result_id) AS targeted_customers,
    SUM(cr.responded) AS total_responses,
    SUM(cr.retained) AS total_retained,
    ROUND(SUM(cr.offer_cost)::numeric, 2) AS actual_spend,
    ROUND(SUM(cr.simulated_revenue_saved)::numeric, 2) AS simulated_revenue_saved
FROM retention_campaigns rc
LEFT JOIN campaign_results cr ON rc.campaign_id = cr.campaign_id
GROUP BY rc.campaign_id, rc.campaign_name, rc.strategy_type, rc.budget;

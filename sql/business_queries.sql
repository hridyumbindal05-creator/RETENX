-- ============================================================================
-- RETENX Enterprise Business Analytics SQL Library (26 Production Queries)
-- Demonstrates: CTEs, Window Functions, Joins, Subqueries, CASE, Ranking,
-- Cohort Analysis, RFM Segmentation, Revenue, Churn, CLV, MoM Growth.
-- ============================================================================

-- Q01: Executive KPI Summary (Total, Active, Churned, Churn Rate, Retention Rate)
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN churn_actual = 0 THEN 1 ELSE 0 END) AS active_customers,
    SUM(CASE WHEN churn_actual = 1 THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct,
    ROUND((1.0 - AVG(churn_actual)) * 100.0, 2) AS retention_rate_pct
FROM customers;

-- Q02: Monthly Recurring Revenue (MRR) & ARPU by Subscription Status
SELECT
    s.status,
    COUNT(*) AS subscription_count,
    ROUND(SUM(s.monthly_recurring_revenue), 2) AS total_mrr,
    ROUND(AVG(s.monthly_recurring_revenue), 2) AS arpu
FROM subscriptions s
GROUP BY s.status
ORDER BY total_mrr DESC;

-- Q03: Churn Rate by Value Tier with Revenue Exposure
SELECT
    c.value_tier,
    COUNT(*) AS customer_count,
    SUM(c.churn_actual) AS churned_count,
    ROUND(AVG(c.churn_actual) * 100.0, 2) AS churn_rate_pct,
    ROUND(SUM(CASE WHEN c.churn_actual = 1 THEN s.monthly_recurring_revenue ELSE 0 END), 2) AS churned_mrr
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
GROUP BY c.value_tier
ORDER BY churn_rate_pct DESC;

-- Q04: Complaint Impact on Churn (Statistical Differential)
SELECT
    CASE WHEN complains = 1 THEN 'Has Complaint' ELSE 'No Complaint' END AS complaint_status,
    COUNT(*) AS customers,
    SUM(churn_actual) AS churned,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct,
    ROUND(AVG(customer_value), 2) AS avg_customer_value
FROM customers
GROUP BY complains;

-- Q05: Tariff Plan Performance & Churn Comparison
SELECT
    tariff_plan_label,
    COUNT(*) AS customers,
    ROUND(AVG(subscription_length), 1) AS avg_tenure_months,
    ROUND(AVG(customer_value), 2) AS avg_value,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct
FROM customers
GROUP BY tariff_plan_label;

-- Q06: Tenure Bucket Lifecycle Churn Curve
SELECT
    tenure_bucket,
    COUNT(*) AS customers,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct,
    ROUND(AVG(engagement_score), 2) AS avg_engagement_score
FROM customers
GROUP BY tenure_bucket
ORDER BY churn_rate_pct DESC;

-- Q07: Monthly Revenue Trend & Month-over-Month (MoM) Growth (CTE + LAG Window)
WITH monthly_rev AS (
    SELECT
        SUBSTR(transaction_date, 1, 7) AS year_month,
        ROUND(SUM(amount), 2) AS monthly_revenue,
        COUNT(*) AS transaction_count
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY SUBSTR(transaction_date, 1, 7)
)
SELECT
    year_month,
    monthly_revenue,
    transaction_count,
    LAG(monthly_revenue) OVER (ORDER BY year_month) AS prev_month_revenue,
    ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year_month)) * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_rev
ORDER BY year_month;

-- Q08: RFM (Recency, Frequency, Monetary) Customer Segmentation (CTE + NTILE)
WITH rfm_raw AS (
    SELECT
        customer_id,
        MAX(transaction_date) AS last_tx_date,
        COUNT(*) AS frequency,
        ROUND(SUM(amount), 2) AS monetary
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT
        customer_id,
        last_tx_date,
        frequency,
        monetary,
        NTILE(4) OVER (ORDER BY last_tx_date ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC) AS m_score
    FROM rfm_raw
)
SELECT
    customer_id,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score) AS rfm_total,
    CASE
        WHEN (r_score + f_score + m_score) >= 10 THEN 'Champions'
        WHEN (r_score + f_score + m_score) >= 8 THEN 'Loyal Customers'
        WHEN (r_score + f_score + m_score) >= 5 THEN 'At Risk'
        ELSE 'Hibernating'
    END AS rfm_segment
FROM rfm_scores
ORDER BY rfm_total DESC;

-- Q09: RFM Segment Summary Aggregation
WITH rfm_raw AS (
    SELECT
        customer_id,
        MAX(transaction_date) AS last_tx_date,
        COUNT(*) AS frequency,
        SUM(amount) AS monetary
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT
        customer_id,
        monetary,
        NTILE(4) OVER (ORDER BY last_tx_date ASC) +
        NTILE(4) OVER (ORDER BY frequency ASC) +
        NTILE(4) OVER (ORDER BY monetary ASC) AS rfm_total
    FROM rfm_raw
),
segmented AS (
    SELECT
        customer_id,
        monetary,
        CASE
            WHEN rfm_total >= 10 THEN 'Champions'
            WHEN rfm_total >= 8 THEN 'Loyal Customers'
            WHEN rfm_total >= 5 THEN 'At Risk'
            ELSE 'Hibernating'
        END AS rfm_segment
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(SUM(monetary), 2) AS total_spend,
    ROUND(AVG(monetary), 2) AS avg_spend
FROM segmented
GROUP BY rfm_segment
ORDER BY total_spend DESC;

-- Q10: Top 20 High-Value Customers Ranked by Expected Revenue at Risk (RANK Window)
SELECT
    c.customer_id,
    c.value_tier,
    s.monthly_recurring_revenue,
    cp.churn_probability,
    cp.expected_revenue_at_risk,
    RANK() OVER (ORDER BY cp.expected_revenue_at_risk DESC) AS risk_rank
FROM customers c
JOIN subscriptions s ON c.customer_id = s.customer_id
JOIN churn_predictions cp ON c.customer_id = cp.customer_id
ORDER BY risk_rank
LIMIT 20;

-- Q11: Revenue Concentration (Pareto Top 20% Customers Share)
WITH ranked_cust AS (
    SELECT
        c.customer_id,
        s.monthly_recurring_revenue,
        NTILE(5) OVER (ORDER BY s.monthly_recurring_revenue DESC) AS revenue_quintile
    FROM customers c
    JOIN subscriptions s ON c.customer_id = s.customer_id
)
SELECT
    revenue_quintile,
    COUNT(*) AS customers,
    ROUND(SUM(monthly_recurring_revenue), 2) AS quintile_mrr,
    ROUND(SUM(monthly_recurring_revenue) * 100.0 / (SELECT SUM(monthly_recurring_revenue) FROM subscriptions), 2) AS mrr_share_pct
FROM ranked_cust
GROUP BY revenue_quintile
ORDER BY revenue_quintile;

-- Q12: Cohort Retention Analysis by Subscription Start Quarter
SELECT
    SUBSTR(s.start_date, 1, 4) || '-Q' || ((CAST(SUBSTR(s.start_date, 6, 2) AS INTEGER) - 1) / 3 + 1) AS start_cohort,
    COUNT(*) AS cohort_size,
    SUM(CASE WHEN c.churn_actual = 0 THEN 1 ELSE 0 END) AS retained_customers,
    ROUND(AVG(1 - c.churn_actual) * 100.0, 2) AS retention_rate_pct
FROM subscriptions s
JOIN customers c ON s.customer_id = c.customer_id
GROUP BY start_cohort
ORDER BY start_cohort;

-- Q13: Customer Lifetime Value (CLV) Estimation by Plan Tier
SELECT
    sp.plan_name,
    sp.tier,
    COUNT(*) AS subscribers,
    ROUND(AVG(s.monthly_recurring_revenue), 2) AS avg_mrr,
    ROUND(AVG(c.subscription_length), 1) AS avg_tenure_months,
    ROUND(AVG(s.monthly_recurring_revenue * c.subscription_length), 2) AS realized_ltv_estimate
FROM subscriptions s
JOIN subscription_plans sp ON s.plan_id = sp.plan_id
JOIN customers c ON s.customer_id = c.customer_id
GROUP BY sp.plan_name, sp.tier
ORDER BY realized_ltv_estimate DESC;

-- Q14: Support Ticket Volume & Satisfaction vs Churn
SELECT
    st.category,
    COUNT(*) AS ticket_count,
    ROUND(AVG(st.resolution_hours), 1) AS avg_resolution_hrs,
    ROUND(AVG(st.satisfaction_score), 2) AS avg_csat,
    ROUND(AVG(c.churn_actual) * 100.0, 2) AS customer_churn_rate_pct
FROM support_tickets st
JOIN customers c ON st.customer_id = c.customer_id
GROUP BY st.category
ORDER BY ticket_count DESC;

-- Q15: Payment Channel Failure Rate Analysis
SELECT
    payment_method,
    COUNT(*) AS total_payments,
    SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END) AS failed_payments,
    ROUND(AVG(CASE WHEN payment_status = 'Failed' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS failure_rate_pct
FROM payments
GROUP BY payment_method
ORDER BY failure_rate_pct DESC;

-- Q16: Transaction Channel Revenue Breakdown
SELECT
    channel,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount), 2) AS total_amount,
    ROUND(AVG(amount), 2) AS avg_ticket_size
FROM transactions
WHERE status = 'Completed'
GROUP BY channel
ORDER BY total_amount DESC;

-- Q17: Retention Campaign ROI & Response Rate
SELECT
    rc.campaign_id,
    rc.campaign_name,
    rc.strategy_type,
    COUNT(cr.result_id) AS targeted,
    SUM(cr.responded) AS responses,
    SUM(cr.retained) AS retained,
    ROUND(SUM(cr.offer_cost), 2) AS total_cost,
    ROUND(SUM(cr.simulated_revenue_saved), 2) AS simulated_saved,
    ROUND((SUM(cr.simulated_revenue_saved) - SUM(cr.offer_cost)) * 100.0 / NULLIF(SUM(cr.offer_cost), 0), 2) AS roi_pct
FROM retention_campaigns rc
JOIN campaign_results cr ON rc.campaign_id = cr.campaign_id
GROUP BY rc.campaign_id, rc.campaign_name, rc.strategy_type
ORDER BY roi_pct DESC;

-- Q18: Age Group Behavioral & Churn Profile
SELECT
    age_group,
    COUNT(*) AS customers,
    ROUND(AVG(age), 1) AS avg_age,
    ROUND(AVG(seconds_of_use), 0) AS avg_seconds_of_use,
    ROUND(AVG(frequency_of_sms), 1) AS avg_sms,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct
FROM customers
GROUP BY age_group
ORDER BY age_group;

-- Q19: Engagement Score Quartile vs Churn Risk
WITH eng_quartiles AS (
    SELECT
        customer_id,
        engagement_score,
        churn_actual,
        NTILE(4) OVER (ORDER BY engagement_score ASC) AS eng_quartile
    FROM customers
)
SELECT
    eng_quartile,
    COUNT(*) AS customers,
    ROUND(MIN(engagement_score), 2) AS min_score,
    ROUND(MAX(engagement_score), 2) AS max_score,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct
FROM eng_quartiles
GROUP BY eng_quartile
ORDER BY eng_quartile;

-- Q20: Customer Interaction Sentiment by Churn Outcome
SELECT
    CASE WHEN c.churn_actual = 1 THEN 'Churned' ELSE 'Retained' END AS outcome,
    COUNT(ci.interaction_id) AS interactions,
    ROUND(AVG(ci.sentiment_score), 3) AS avg_sentiment
FROM customer_interactions ci
JOIN customers c ON ci.customer_id = c.customer_id
GROUP BY c.churn_actual;

-- Q21: Running Cumulative Revenue by Month (Window SUM)
WITH monthly_rev AS (
    SELECT
        SUBSTR(transaction_date, 1, 7) AS year_month,
        SUM(amount) AS m_rev
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY SUBSTR(transaction_date, 1, 7)
)
SELECT
    year_month,
    ROUND(m_rev, 2) AS monthly_revenue,
    ROUND(SUM(m_rev) OVER (ORDER BY year_month), 2) AS cumulative_revenue
FROM monthly_rev
ORDER BY year_month;

-- Q22: High Call Failure Outliers (> 90th Percentile Proxy)
SELECT
    CASE WHEN call_failure >= 15 THEN 'High Failure (15+)' ELSE 'Normal (<15)' END AS failure_band,
    COUNT(*) AS customers,
    ROUND(AVG(churn_actual) * 100.0, 2) AS churn_rate_pct
FROM customers
GROUP BY failure_band;

-- Q23: Churn Risk Tier Distribution from Latest Model Predictions
SELECT
    risk_tier,
    COUNT(*) AS customers,
    ROUND(AVG(churn_probability) * 100.0, 2) AS avg_prob_pct,
    ROUND(SUM(expected_revenue_at_risk), 2) AS total_revenue_at_risk
FROM churn_predictions
GROUP BY risk_tier
ORDER BY total_revenue_at_risk DESC;

-- Q24: Auto-Renew Adoption vs Churn Rate
SELECT
    CASE WHEN s.auto_renew = 1 THEN 'Auto-Renew Enabled' ELSE 'Manual Renewal' END AS renewal_mode,
    COUNT(*) AS subscriptions,
    ROUND(AVG(c.churn_actual) * 100.0, 2) AS churn_rate_pct
FROM subscriptions s
JOIN customers c ON s.customer_id = c.customer_id
GROUP BY s.auto_renew;

-- Q25: Top 10 Customers by Total Transaction Spend (Subquery + Join)
SELECT
    c.customer_id,
    c.value_tier,
    c.tariff_plan_label,
    tx.total_spend,
    tx.tx_count
FROM customers c
JOIN (
    SELECT customer_id, ROUND(SUM(amount), 2) AS total_spend, COUNT(*) AS tx_count
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY customer_id
) tx ON c.customer_id = tx.customer_id
ORDER BY tx.total_spend DESC
LIMIT 10;

-- Q26: Model Comparison Audit Query
SELECT
    model_name,
    version,
    ROUND(accuracy * 100, 2) AS accuracy_pct,
    ROUND(precision * 100, 2) AS precision_pct,
    ROUND(recall * 100, 2) AS recall_pct,
    ROUND(f1_score * 100, 2) AS f1_pct,
    ROUND(roc_auc, 4) AS roc_auc,
    ROUND(pr_auc, 4) AS pr_auc,
    is_selected
FROM model_versions
ORDER BY roc_auc DESC;

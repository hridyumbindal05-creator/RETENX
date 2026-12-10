# RETENX KPI Dictionary, Data Dictionary & Financial Assumptions

## 1. KPI Dictionary
| KPI Name | Formula | Data Source |
|---|---|---|
| **Churn Rate (%)** | `(Churned Customers / Total Customers) * 100` | UCI Iranian Churn (`churn_actual`) |
| **Retention Rate (%)** | `100 - Churn Rate (%)` | Derived |
| **Active MRR ($)** | `SUM(monthly_recurring_revenue)` where `status = 'Active'` | `SYNTHETIC_DEMO` (`subscriptions`) |
| **ARPU ($)** | `Total MRR / Total Customers` | `SYNTHETIC_DEMO` (`subscriptions`) |
| **Estimated Realized CLV ($)** | `ARPU * Average Subscription Length (Months)` | Hybrid (UCI tenure + Synthetic ARPU) |
| **6-Month Expected Revenue at Risk ($)** | `SUM(churn_probability * MRR * 6)` | ML Prediction * Synthetic MRR |
| **Simulated Campaign ROI (%)** | `((Expected Revenue Recovered - Discount Cost - Campaign Spend) / Total Cost) * 100` | SciPy MILP Optimization |
| **Break-Even Retention Rate** | `Campaign Spend / (Targeted Gross Revenue at Risk * (1 - Discount %))` | Financial Sensitivity Model |

## 2. Database Data Dictionary (17 Tables)
1. `users`: Platform user accounts (`id`, `email`, `full_name`, `hashed_password`, `role`, `is_active`, `created_at`).
2. `customer_segments`: Value tier definitions (`segment_id`, `segment_name`, `value_tier`, `min_score`, `max_score`).
3. `customers`: 3,150 UCI subscriber profiles + engineered features (`customer_id`, `owner_user_id`, `segment_id`, `age`, `tariff_plan`, `subscription_length`, `complains`, `customer_value`, `engagement_score`, `churn_actual`, `data_source`).
4. `subscription_plans`: 4 synthetic plans (`plan_id`, `plan_name`, `billing_cycle`, `monthly_fee`, `tier`).
5. `subscriptions`: 3,150 synthetic subscriptions (`subscription_id`, `customer_id`, `plan_id`, `start_date`, `status`, `monthly_recurring_revenue`, `auto_renew`).
6. `transactions`: 105,000 synthetic transactions (`transaction_id`, `customer_id`, `subscription_id`, `transaction_date`, `transaction_type`, `amount`, `channel`, `status`).
7. `payments`: ~65,000 synthetic payment records (`payment_id`, `transaction_id`, `customer_id`, `payment_date`, `payment_method`, `amount`, `payment_status`).
8. `customer_interactions`: 15,000 synthetic engagement events (`interaction_id`, `customer_id`, `interaction_date`, `interaction_type`, `sentiment_score`).
9. `support_tickets`: Synthetic support tickets (`ticket_id`, `customer_id`, `created_date`, `category`, `priority`, `resolution_hours`, `satisfaction_score`, `status`).
10. `model_versions`: Trained ML model registry (`model_id`, `model_name`, `version`, `accuracy`, `precision`, `recall`, `f1_score`, `roc_auc`, `pr_auc`, `is_selected`).
11. `churn_predictions`: Customer-level scored probabilities (`prediction_id`, `customer_id`, `model_id`, `churn_probability`, `risk_tier`, `expected_revenue_at_risk`, `top_risk_factor`).
12. `retention_campaigns`: 4 synthetic retention campaigns (`campaign_id`, `campaign_name`, `strategy_type`, `budget`, `cost_per_customer`, `discount_pct`).
13. `campaign_results`: Simulated customer-level campaign outcomes (`result_id`, `campaign_id`, `customer_id`, `offer_cost`, `responded`, `retained`, `simulated_revenue_saved`).
14. `revenue_forecasts`: 6-month baseline vs retention-adjusted MRR projections (`forecast_id`, `forecast_month`, `baseline_mrr`, `projected_mrr_no_action`, `projected_mrr_with_retention`).
15. `business_scenarios`: User-saved MILP optimization runs (`scenario_id`, `user_id`, `scenario_name`, `budget`, `expected_revenue_recovered`, `expected_roi_pct`).
16. `recommendations`: Grounded management action items (`recommendation_id`, `category`, `priority`, `title`, `rationale`, `data_grounding`).
17. `audit_logs`: Security & action audit trail (`log_id`, `user_id`, `action`, `resource`, `details`, `created_at`).

## 3. Limitations & Future Improvements
- **Single-Operator Observational Dataset:** The UCI Iranian Churn dataset covers 3,150 subscribers from a single telecom operator without native timestamps.
- **Simulated Financial & Campaign Layer:** MRR, transactions, and campaign outcomes are synthetic (`SYNTHETIC_DEMO`) for analytical demonstration.
- **Future Improvements:** Integrate uplift / causal forest modeling on randomized A/B campaign data, real-time Kafka/webhook event ingestion, and automated Power BI Service dataset refresh.

# RETENX Power BI Setup & Dashboard Specification

> **Environment Note:** Microsoft Power BI Desktop is not installed in this build environment, so a binary `.pbix` file is not auto-generated (and no fake `.pbix` is included). All Star Schema CSVs, Excel workbooks, Power Query M scripts, and 22 DAX measures are 100% import-ready for immediate assembly in Power BI Desktop.

## 1. Star Schema Data Model

### Dimension Tables
- `dim_customer` (`customer_id` PK)
- `dim_plan` (`plan_id` PK)
- `dim_date` (`date_key` PK)
- `dim_campaign` (`campaign_id` PK)

### Fact Tables
- `fact_subscriptions` (`subscription_id` PK, `customer_id` FK, `plan_id` FK)
- `fact_transactions` (`transaction_id` PK, `customer_id` FK, `transaction_date` -> `dim_date.date_key`)
- `fact_churn_predictions` (`customer_id` FK)
- `fact_campaign_results` (`result_id` PK, `campaign_id` FK, `customer_id` FK)

## 2. Relationship Configuration
Configure **1-to-Many (1:*)** single-direction relationships:
1. `dim_customer[customer_id]` -> `fact_subscriptions[customer_id]`
2. `dim_customer[customer_id]` -> `fact_transactions[customer_id]`
3. `dim_customer[customer_id]` -> `fact_churn_predictions[customer_id]`
4. `dim_customer[customer_id]` -> `fact_campaign_results[customer_id]`
5. `dim_plan[plan_id]` -> `fact_subscriptions[plan_id]`
6. `dim_date[date_key]` -> `fact_transactions[transaction_date]`
7. `dim_campaign[campaign_id]` -> `fact_campaign_results[campaign_id]`

## 3. Six-Page Dashboard Specification
1. **Executive Overview**: KPI cards (`Total Customers`, `Churn Rate %`, `Active MRR`, `Expected 6M Revenue at Risk`), Segment Churn bar chart, Risk Tier donut.
2. **Customer Intelligence**: Matrix by `value_tier` and `tenure_bucket`, Engagement vs Customer Value scatter plot, Customer 360 drill-through.
3. **Churn Analytics**: Complainant vs Non-Complainant churn comparison, Tariff Plan churn rate, High-Risk customer priority table.
4. **Revenue Intelligence**: Monthly `Completed Transaction Revenue` area chart, `MoM Revenue Growth %` KPI, Segment MRR waterfall.
5. **Retention Strategy**: What-If parameter sliders for Retention Budget & Assumed Success Rate, Expected Recovery table.
6. **Campaign Performance**: `Campaign Spend` vs `Campaign Simulated Saved`, `Campaign ROI %` clustered bar chart, Response Rate funnel.

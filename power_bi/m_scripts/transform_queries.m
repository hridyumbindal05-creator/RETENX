// RETENX Power Query (M) Ingestion Script for Star Schema
// Replace <RETENX_DATA_PATH> with your local path to power_bi/data/

let
    BasePath = "<RETENX_DATA_PATH>",

    // Load Dimension: Customer
    DimCustomerRaw = Csv.Document(File.Contents(BasePath & "\dim_customer.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    DimCustomerPromoted = Table.PromoteHeaders(DimCustomerRaw, [PromoteAllScalars=true]),
    DimCustomerTyped = Table.TransformColumnTypes(DimCustomerPromoted, {
        {"customer_id", type text},
        {"age", Int64.Type},
        {"age_group", Int64.Type},
        {"tariff_plan_label", type text},
        {"status_label", type text},
        {"subscription_length", Int64.Type},
        {"tenure_bucket", type text},
        {"complains", Int64.Type},
        {"customer_value", type number},
        {"value_tier", type text},
        {"engagement_score", type number},
        {"churn", Int64.Type},
        {"data_source", type text}
    })
in
    DimCustomerTyped

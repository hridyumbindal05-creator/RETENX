# Dataset Documentation & Attribution

## 1. Primary Real Dataset: UCI Iranian Churn Dataset

- **Source:** UCI Machine Learning Repository (Dataset ID: 563)
- **URL:** https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Records:** 3,150 telecom subscriber observations
- **Target Variable:** `Churn` (0 = Non-churn, 1 = Churn)
- **Attributes:**
  1. `Call Failure`: Number of call failures
  2. `Complains`: Binary (0 = No complaint, 1 = Complaint)
  3. `Subscription Length`: Total months of subscription
  4. `Charge Amount`: Ordinal (0 = lowest amount, 9 = highest amount)
  5. `Seconds of Use`: Total seconds of calls
  6. `Frequency of use`: Total number of calls
  7. `Frequency of SMS`: Total number of text messages
  8. `Distinct Called Numbers`: Total number of distinct phone numbers called
  9. `Age Group`: Ordinal (1 = younger age, 5 = older age)
  10. `Tariff Plan`: Binary (1 = Pay as you go, 2 = Contractual)
  11. `Status`: Binary (1 = Active, 2 = Non-active)
  12. `Age`: Customer age in years
  13. `Customer Value`: Calculated value of customer
  14. `Churn`: Binary class label (1 = Churn, 0 = Non-churn)

### Limitations
- Single-region telecom dataset (Iranian telecom operator) over a 12-month observation window.
- Does not include native customer IDs, timestamps, or real-world monetary currency units (amounts are normalized/ordinal).
- Some rows share identical discretized feature vectors; retained with `is_exact_duplicate_profile` flag and handled carefully during ML splitting.

## 2. Synthetic Transactional Dataset (`data/synthetic/`)

- **Classification:** `SYNTHETIC_DEMO` (deterministic generation using `seed=42`).
- **Purpose:** Demonstrate enterprise-scale SQL analytics, RFM segmentation, cohort retention, MRR trends, and campaign ROI modeling with >100,000 transactional records.
- **Disclaimer:** Synthetic transactions, payments, support tickets, and campaign outcomes are **not** real company observations and are explicitly labeled `SYNTHETIC_DEMO` in all tables and reports.

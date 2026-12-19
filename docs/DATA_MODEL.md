# Data model

```mermaid
erDiagram
    dim_brand ||--o{ dim_vehicle : has
    dim_vehicle_type |o--o{ dim_vehicle : classifies
    dim_dealership |o--o{ dim_vehicle : sells
    dim_vehicle_type ||--o| insurance_rates : "is insured at"
    dim_vehicle ||--o{ fact_vehicle_price_history : "changes price"
    dim_vehicle |o--o{ financing_scenarios : "is simulated in"
    etl_execution_logs |o--o{ fact_vehicle_price_history : records
    etl_execution_logs ||--o{ etl_data_quality_errors : reports

    dim_brand {
        int brand_id PK
        varchar name UK
    }
    dim_vehicle_type {
        int vehicle_type_id PK
        varchar code UK
        varchar name
    }
    dim_dealership {
        int dealership_id PK
        varchar name UK
    }
    dim_vehicle {
        int vehicle_id PK
        varchar source_slug UK "natural key at the source"
        varchar source_url
        int brand_id FK
        int vehicle_type_id FK "null if not published"
        int dealership_id FK "null if not published"
        varchar model
        varchar version "null: not published"
        varchar source_type_label "type as published"
        numeric price_usd "current price, over 0"
        varchar fuel_type
        varchar transmission
        int passengers
        int doors
        varchar image_url "null unless reuse is allowed"
        varchar availability
        timestamptz first_seen_at
        timestamptz extracted_at
        timestamptz last_seen_at
        timestamptz detail_extracted_at
        boolean is_active
    }
    fact_vehicle_price_history {
        int price_history_id PK
        int vehicle_id FK "unique with observed_at"
        int run_id FK
        numeric price_usd
        numeric previous_price_usd "null for the first price"
        timestamptz observed_at
    }
    insurance_rates {
        int insurance_rate_id PK
        int vehicle_type_id FK, UK
        numeric annual_premium_usd
        timestamptz updated_at
    }
    financing_scenarios {
        uuid scenario_id PK
        int vehicle_id FK
        numeric price_usd
        numeric down_payment_usd "between 0 and price"
        numeric annual_rate_pct
        int term_months
        numeric monthly_budget_usd
        numeric monthly_payment_usd
        numeric total_interest_usd
        varchar vehicle_type_code
        timestamptz created_at
    }
    etl_execution_logs {
        int run_id PK
        varchar status "RUNNING SUCCESS PARTIAL FAILED"
        varchar trigger
        varchar data_source "bgeneral or synthetic"
        varchar source_url
        timestamptz started_at
        timestamptz finished_at
        int expected_count
        int extracted_count
        int loaded_count
        int rejected_count
        int new_count
        int price_change_count
        int deactivated_count
        int request_count
        text message
    }
    etl_data_quality_errors {
        int error_id PK
        int run_id FK
        varchar source_slug
        varchar rule
        varchar severity "WARNING or ERROR"
        varchar field
        varchar raw_value
        text message
        timestamptz created_at
    }
```

- `extracted_at` is the last time the vehicle was loaded with valid data. `last_seen_at` also advances when it is still listed but its data was rejected.
- Withdrawn vehicles are kept with `is_active = false`, so their history remains.
- Vehicle types and insurance rates are created by the first migration. Change a rate with `PUT /api/v1/admin/insurance/rates/{type}`.

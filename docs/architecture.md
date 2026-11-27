# Warehouse Architecture and Dimensional Model

## Logical flow

```mermaid
flowchart TD
 A[UCI Online Retail Excel workbook] --> B[Python extraction]
 B --> C[Data validation and cleaning with Pandas]
 C --> D[Dimensional transformation]
 D --> E[(Supabase PostgreSQL warehouse)]
 E --> F[Analytical SQL queries]
 E --> G[Python mining layer]
 G --> H[Apriori association rules]
 G --> I[K-means RFM segmentation]
 F --> J[FastAPI]
 H --> J
 I --> J
 J --> K[React-free static web dashboard]
```

The supplied interface is plain HTML/CSS/JavaScript with Chart.js to keep the prototype easy to run. A React front end can replace it without changing the warehouse or mining layers.

## Star schema

```mermaid
erDiagram
 DIM_DATE ||--o{ FACT_SALES : date_key
 DIM_PRODUCT ||--o{ FACT_SALES : product_key
 DIM_CUSTOMER ||--o{ FACT_SALES : customer_key
 DIM_STORE ||--o{ FACT_SALES : store_key
 DIM_DATE { int date_key PK date full_date int day int month int quarter int year }
 DIM_PRODUCT { int product_key PK string product_id string product_name string category decimal unit_price }
 DIM_CUSTOMER { int customer_key PK string customer_id }
 DIM_STORE { int store_key PK string store_id string store_name }
 FACT_SALES { bigint sales_key PK string invoice_id int date_key FK int product_key FK int customer_key FK int store_key FK int quantity decimal unit_price decimal revenue }
```

## Fact grain and measures

One record in `fact_sales` represents one product line on an invoice. Measures are quantity and line revenue. Dimensions provide the descriptive context for slicing sales by date, product, customer and store.

## Design notes

- Date key uses `YYYYMMDD` as an integer surrogate-like key for simple date joins.
- Product, customer and store dimensions use generated integer keys and retain source-system identifiers as unique business keys.
- This prototype uses a full-refresh ETL strategy. A production warehouse should use staged loads, idempotent upserts, change-data capture where available, and explicit handling for late-arriving dimensions and returns.
- The demonstration dataset does not include actual store names, so store IDs are used as labels. Enrich this dimension only when the source provides trustworthy attributes.

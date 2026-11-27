# Dataset documentation — UCI Online Retail

## Source and provenance
- Provider: UCI Machine Learning Repository
- Dataset: Online Retail
- Official record: https://archive.ics.uci.edu/dataset/352/online+retail
- File included: `data/Online Retail.xlsx`
- Licence: CC BY 4.0 (attribute UCI and the dataset authors/provider when redistributing or publishing derived work; verify the current repository record).
- Original source describes transactions for a UK-based, registered, non-store online retail business between 1 December 2010 and 9 December 2011.

## Original fields
`InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`.

## Warehouse mapping
- InvoiceNo → invoice_id
- StockCode → product_id
- Description → product_name
- Quantity → quantity
- InvoiceDate → invoice_date
- UnitPrice → unit_price
- CustomerID → customer_id
- Country → store_id / geographic reporting dimension (the source does not provide physical store IDs)

## Preparation decisions
1. Parse the Excel workbook with pandas/openpyxl.
2. Remove cancelled invoices identified by invoice numbers beginning with `C` from the positive-sales analysis.
3. Remove rows missing required invoice, date, customer, country, product, quantity or price fields. Customer IDs are required for RFM segmentation.
4. Exclude non-positive quantities and prices from the sales and basket analysis. These may represent returns/adjustments and are not modelled in this prototype; this is a limitation, not a claim that returns do not exist.
5. Aggregate repeated product lines within the same invoice/product/date/customer/country grain.
6. Calculate line revenue as quantity × unit price. Original currency is GBP; no currency conversion is performed.
7. Product categories are not supplied in the source, so the warehouse uses an explicit unclassified value rather than inventing categories.

## Limitations
- UK online-retail data; it does not represent Ghanaian retail behaviour.
- CustomerID is missing for some source rows; these are excluded because customer-level mining requires an ID.
- Country is used as the geographic dimension, not misrepresented as a physical store.
- Returns/cancellations are excluded from positive sales analysis in this prototype.
- Apriori is restricted to the 100 most frequently purchased products to control memory/runtime. This candidate restriction must be disclosed when interpreting rules.
- The dataset covers a historical period and should not be treated as current market conditions.

## Reproducibility
Run `python -m etl.pipeline --input "data/Online Retail.xlsx"`. The pipeline prints cleaned row/customer/product/country counts and total positive-sales revenue before loading the warehouse.

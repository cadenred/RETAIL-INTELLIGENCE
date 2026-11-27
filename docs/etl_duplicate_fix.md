# ETL correction: repeated invoice-product lines

The UCI Online Retail source can contain multiple source rows for the same invoice and stock code (for example, because a product line was recorded more than once or at different timestamps/prices).

The warehouse fact grain is one row per invoice-product pair. The ETL now calculates source-row revenue first, then groups by `invoice_id` and `product_id`, sums quantity and line revenue, and calculates a weighted unit price. This preserves total line revenue and guarantees that `(invoice_id, product_key)` is unique.

The corrected preparation check on the included UCI workbook produced 387,841 aggregated invoice-product rows, 4,338 customers, 3,665 products, 37 countries, and £8,911,407.90 in sales revenue after excluding cancelled invoices, non-positive quantities/prices, and rows without required customer/date fields. These figures are specific to the current cleaning rules.

If a previous ETL attempt failed during the fact load, rerun the full ETL command. The loader performs a full refresh of the warehouse tables before loading, so it rebuilds the fact table consistently. Do not manually delete random rows.

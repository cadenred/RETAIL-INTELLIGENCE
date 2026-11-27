# Project Demonstration Guide (5–8 minutes)

1. **Problem and objective (45 sec):** Explain the retail analytics problem and the selected domain.
2. **Data source (45 sec):** Show the UCI Online Retail Excel workbook, its fields, official source and limitations.
3. **Warehouse (90 sec):** Show Supabase/PostgreSQL tables and explain the fact grain and star schema.
4. **ETL (60 sec):** Run `python -m etl.pipeline --input ...`; explain validation, transformations and loading.
5. **Data mining (2 min):** Call `/api/mining`; explain an Apriori rule using support/confidence/lift and the K-means RFM clusters using silhouette score.
6. **Dashboard (60 sec):** Show KPIs, monthly revenue, top products, association rules and customer segments.
7. **Evaluation and limitations (45 sec):** Present actual measured metrics and explain limitations.

Do not present historical UK dataset patterns as current Ghanaian retailer insights.

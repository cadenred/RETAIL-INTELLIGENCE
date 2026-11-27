# ELEC 411 Technical Report
## Design and Implementation of a Retail Data Warehouse and Data Mining Solution for Sales Analysis, Customer Segmentation and Market Basket Analysis

> **Draft/template note:** This report is a structured starting draft using the UCI Online Retail dataset. Run the complete pipeline and mining algorithms, insert actual output tables/figures, and revise all findings to match measured results before submission.

## Abstract

This project designs and implements a retail data warehouse and data mining prototype to support sales analysis, customer segmentation and market-basket analysis. The solution uses a dimensional PostgreSQL warehouse, a Python-based ETL workflow, Apriori association-rule mining, K-means customer segmentation using recency, frequency and monetary features, and a web dashboard. The implementation uses the UCI Online Retail workbook. The final study must report measured outputs from the executed pipeline and discuss the source and coverage limitations.

# Chapter One: Introduction

### 1.1 Background
Retailers generate transaction records containing product, customer, date, quantity and price information. When these records are stored in operational formats without an analytical structure, it can be difficult to compare performance over time, identify customer groups or discover products that are frequently purchased together. A data warehouse organises historical data for analysis, while data mining techniques can identify patterns that are not obvious from individual transactions.

### 1.2 Problem statement
The project addresses the analytical problem of limited visibility into sales performance and purchasing behaviour when transaction records are not consolidated into an analysis-ready repository. The system is intended to demonstrate how structured historical data and mining methods can support evidence-informed retail decisions. This statement should be contextualised with evidence from the selected real organisation or dataset; do not imply that a specific retailer has this problem without evidence.

### 1.3 Aim
To design and implement a retail data warehouse and data mining solution for sales analysis, customer segmentation and market-basket analysis.

### 1.4 Objectives
1. Identify and document a suitable retail transaction data source.
2. Design a star-schema warehouse with fact and dimension tables.
3. Implement an ETL pipeline to clean, transform and load transaction data.
4. Apply Apriori to discover association rules among products.
5. Apply K-means to segment customers using RFM features.
6. Evaluate the mining outputs with suitable metrics.
7. Present warehouse summaries and mining results through an interactive dashboard.

### 1.5 Scope
The prototype covers transaction-line sales, date, product, customer and store dimensions, descriptive sales analysis, association-rule mining and RFM customer segmentation. It does not establish causal relationships, guarantee future demand, or provide a complete production point-of-sale system.

### 1.6 Significance
The project demonstrates how a retail data warehouse and data mining workflow can convert transaction records into organised analytical information. Potential users include retail managers and analysts. Any claimed business benefit must be supported by evaluation with real data and stakeholder feedback.

# Chapter Two: Literature Review

Develop this chapter using verified academic and technical sources. Cover:
- Data warehouse concepts, subject orientation, integration, time variance and non-volatility.
- Dimensional modelling, star schemas, fact-table grain and conformed dimensions.
- ETL/ELT and data quality.
- Retail sales analytics and RFM analysis.
- Association-rule learning, Apriori, support, confidence and lift.
- Partition-based clustering, K-means, feature scaling and silhouette coefficient.
- Related retail analytics systems and the gap addressed by this prototype.

**Reference guidance:** Add only sources that have been read and verified. Useful foundational works to locate and verify include Kimball and Ross, *The Data Warehouse Toolkit*; Agrawal and Srikant's work on fast algorithms for mining association rules; and Rousseeuw's work on silhouette analysis. Confirm publication details and required citation style before submission.

# Chapter Three: Methodology and System Design

### 3.1 Research and development approach
Describe the iterative design, implementation and testing approach. Explain how the selected dataset was obtained and why it is suitable.

### 3.2 Data source and preparation
Insert the actual source, licence, coverage, row count, field dictionary and data quality findings. Explain handling of missing values, duplicate invoice/product rows, invalid dates, non-positive quantities/prices and returns. The packaged demonstration excludes non-positive quantity/price rows; if the real source contains returns, document a separate returns treatment rather than silently discarding them.

### 3.3 Warehouse architecture
Insert the architecture diagram from `architecture.md`. Explain the extraction, transformation, loading, warehouse, mining and presentation layers.

### 3.4 Dimensional model
Explain the star schema and state the fact grain: one product line per invoice. Describe each dimension and each measure. Include the ER diagram and data dictionary.

### 3.5 ETL workflow
Describe extraction, validation, cleaning, derivation of line revenue, dimension loading, surrogate-key lookup and fact loading. Discuss the packaged full-refresh approach and how a production incremental approach would differ.

### 3.6 Data mining methodology
**Apriori:** Convert each invoice into a set of products, mine frequent itemsets, then derive rules using support and confidence thresholds. Rank/interpret rules with lift. Explain that association does not establish causality.

**K-means:** Aggregate transactions per customer to calculate recency (days since latest purchase), frequency (distinct invoices) and monetary value (sum of revenue). Standardise features, fit K-means and assess candidate cluster counts. Report silhouette score and interpret cluster profiles. State the selected number of clusters and justify it with actual results.

# Chapter Four: Implementation and Results

Describe the software environment and implementation. Include screenshots of the database tables, ETL run, API documentation, dashboard and mining results.

Insert actual result tables:

**Table 4.1: Data preparation summary**

| Measure | Result |
|---|---|
| Raw rows | [Insert] |
| Rows after cleaning | [Insert] |
| Rows removed and reasons | [Insert] |
| Unique invoices | [Insert] |
| Unique customers | [Insert] |
| Unique products | [Insert] |

**Table 4.2: Example Apriori rules**

| Antecedent | Consequent | Support | Confidence | Lift |
|---|---|---:|---:|---:|
| [Measured result] | [Measured result] | [ ] | [ ] | [ ] |

**Table 4.3: K-means cluster profiles**

| Cluster | Customers | Mean recency | Mean frequency | Mean monetary value |
|---|---:|---:|---:|---:|
| [Measured result] | [ ] | [ ] | [ ] | [ ] |

Report the measured silhouette score and explain the cluster characteristics. Include monthly revenue and top-product charts from the dashboard. Never leave placeholders in the final report.

# Chapter Five: Evaluation and Conclusion

### 5.1 Evaluation
For association rules, report support, confidence and lift and discuss whether the rules are sufficiently frequent and useful. For clustering, report silhouette score, cluster sizes, separation and business interpretability. Discuss sensitivity to thresholds, feature scaling and cluster count.

### 5.2 Discussion
Relate findings to the stated objectives and literature. Distinguish measured observations from recommendations and avoid causal claims.

### 5.3 Limitations
Discuss dataset representativeness, missing attributes, historical UK-only source coverage, customer identifier quality, limited store context, threshold sensitivity and the fact that clusters are descriptive rather than predictive.

### 5.4 Conclusion and recommendations
Summarise what was implemented and what the measured results support. Give recommendations only when justified by the findings.

### 5.5 Future work
Possible extensions include incremental ETL, return modelling, product/category enrichment, real POS integration, time-series forecasting, privacy controls, user authentication, and stakeholder validation.

## References
[Insert verified sources using the citation style required by the department.]

## Appendices
- SQL schema and data dictionary.
- ETL and mining source code references.
- Additional result tables.
- Screenshots and demonstration evidence.

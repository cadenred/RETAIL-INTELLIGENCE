# Requirements Traceability Matrix

| # | Required by assignment | Implementation location | Evidence to capture |
|---|---|---|---|
| 1 | Organisational problem, objectives, analytical requirements | `docs/technical_report.md` | Approved problem statement/objectives |
| 2 | Identify, acquire, describe data sources | `data/`, `docs/dataset_documentation.md` | Source page/licence, data dictionary, quality report |
| 3 | Warehouse architecture and dimensional model | `docs/architecture.md` | Architecture and star-schema diagrams |
| 4 | Small warehouse prototype with fact/dimension tables | `sql/schema.sql`, `backend/models.py` | Supabase table/relationship screenshots and row counts |
| 5 | ETL/ELT or preparation workflow | `etl/pipeline.py` | Successful ETL output/log and documented transformations |
| 6 | At least two mining algorithms | `mining/algorithms.py` | Apriori rules and K-means output |
| 7 | Evaluate results with metrics | `mining/algorithms.py`, report | Support, confidence, lift, silhouette and interpretation |
| 8 | Visual reports/dashboard | `frontend/` | Dashboard screenshots with live API data |
| 9 | Report, source code, dataset documentation, demonstration | `docs/`, repository | Final report, source archive, dataset notes, demo |

The source code is a prototype and should be tested in the target environment. A successful local demonstration is not proof of a deployed Supabase instance; capture evidence from the actual deployment used for submission.

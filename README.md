# Retail Intelligence and Analytics Platform — ELEC 411

This project implements a retail data warehouse and data mining prototype using the **UCI Online Retail** dataset included at `data/Online Retail.xlsx`.

## What is included
- React-free static web dashboard (`frontend/`) served locally.
- FastAPI backend (`backend/`).
- Supabase/PostgreSQL-compatible star-schema warehouse (`sql/schema.sql`, SQLAlchemy models).
- Python ETL for the original UCI Excel workbook (`etl/pipeline.py`).
- Apriori market-basket analysis and K-means RFM segmentation (`mining/algorithms.py`).
- Dataset provenance and cleaning decisions (`docs/dataset_documentation.md`).
- Academic report draft and assignment traceability documents (`docs/`).

## Important: what credentials are required?
The Supabase project URL and `sb_publishable_...` key you supplied are **not sufficient** for this project's Python ETL to write directly to PostgreSQL. The publishable key is intended for client-side Supabase access; it is not a database password.

You also need the **Postgres database password** or a full PostgreSQL connection URI from Supabase Dashboard → **Connect** → **Connection string** → **URI**. Do not send the database password in chat. Put it only in your local `.env` file.

## Run locally first (recommended)
Requires Python 3.10+.

### Windows PowerShell
```powershell
cd retail_intelligence_project
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Leave DATABASE_URL commented/unset for local SQLite testing.
python -m etl.pipeline --input "data/Online Retail.xlsx"
python run.py
```
Open `http://127.0.0.1:8000/docs` for API documentation. In another terminal:
```powershell
cd retail_intelligence_project
python -m http.server 5500 --directory frontend
```
Open `http://127.0.0.1:5500`.

### macOS / Linux
```bash
cd retail_intelligence_project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m etl.pipeline --input "data/Online Retail.xlsx"
python run.py
```
In another terminal run `python -m http.server 5500 --directory frontend`, then open `http://127.0.0.1:5500`.

The ETL command performs the initial load. It prints the number of loaded rows, customers, products, countries and total positive-sales revenue. The API also provides `POST /api/etl/run` to rerun the full-refresh pipeline.

## Connect your Supabase project
1. In Supabase, open **Project Settings → Database** or **Connect** and copy the PostgreSQL connection URI. Use the Session Pooler URI if your network cannot connect directly.
2. Copy `.env.example` to `.env` (already done in the local setup above).
3. Set `DATABASE_URL` in `.env` to the URI. SQLAlchemy expects the driver prefix `postgresql+psycopg://`. If Supabase gives `postgresql://`, change only the prefix to `postgresql+psycopg://`.
4. Run the ETL command again. SQLAlchemy creates the schema from the models and loads the data. Alternatively, inspect/run `sql/schema.sql` in the Supabase SQL Editor, but do not run it repeatedly over existing tables without checking for conflicts.
5. Start the API with `python run.py` and open the dashboard.

Example `.env` entry (replace the placeholders locally):
```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_DATABASE_PASSWORD@db.YOUR_PROJECT_REF.supabase.co:5432/postgres
```
Never put the database password or a service-role/secret key in frontend JavaScript or commit `.env` to Git.

## API endpoints
- `GET /api/health` — API/database health.
- `POST /api/etl/run` — reload the included UCI Excel dataset.
- `GET /api/overview` — KPIs, monthly revenue and top products.
- `GET /api/mining` — Apriori rules and K-means customer segments.
- `GET /api/data-quality` — source file quality summary.

## Data and interpretation notes
- The source is UCI Online Retail, a UK online retailer's transaction data covering 1 December 2010 to 9 December 2011. See `docs/dataset_documentation.md` and the official record: https://archive.ics.uci.edu/dataset/352/online+retail.
- The source currency is GBP; no currency conversion is performed.
- Country is used as the geographic dimension because the source does not provide store IDs.
- Cancelled invoices, non-positive quantities/prices, and rows without customer IDs are excluded from positive-sales/customer mining. Explain this choice and its limitations in the report.
- Product categories are not provided; the pipeline does not invent them.
- Apriori is restricted to the 100 most frequently purchased products for tractability. Disclose this when interpreting rules.
- The report is a draft. Run the complete pipeline and algorithms, record actual outputs, add screenshots and references, and revise findings before submission.

## Assignment coverage
See `docs/requirements_traceability.md` and `docs/assignment_checklist.md`. A running application alone is not the full submission: submit the technical report, source code, dataset documentation, warehouse/ETL evidence, algorithm evaluation, and demonstration materials as required by the assignment.


import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from backend.db import engine
from mining.algorithms import run_all, clear_analysis_cache
from etl.pipeline import prepare, load, read_source

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("retailiq")

app = FastAPI(
    title="Retail Intelligence API",
    version="1.1.0",
    description="ELEC 411 retail data warehouse and data mining prototype"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://retail-int.netlify.app",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = PROJECT_ROOT / "data" / "Online Retail.xlsx"


@app.get("/")
def root():
    return {
        "service": "Retail Intelligence API",
        "status": "running",
        "docs": "/docs",
        "health": "/api/health"
    }


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": engine.dialect.name
        }

    except Exception:
        logger.exception("Database health check failed")
        raise HTTPException(
            status_code=503,
            detail="API is running, but the database connection failed. Check DATABASE_URL in Render."
        )


@app.post("/api/etl/run")
def run_etl():

    if not SOURCE_FILE.is_file():
        raise HTTPException(
            status_code=500,
            detail="Source workbook is missing from the deployment."
        )

    try:
        result = load(prepare(SOURCE_FILE))
        clear_analysis_cache()
        return result

    except Exception:
        logger.exception("ETL execution failed")
        raise HTTPException(
            status_code=500,
            detail="ETL failed. Check Render runtime logs."
        )


@app.get("/api/overview")
def overview():

    try:
        with engine.connect() as connection:

            result = connection.execute(text("""
                SELECT
                    COALESCE(SUM(revenue), 0) AS revenue,
                    COUNT(DISTINCT invoice_id) AS invoices,
                    COUNT(DISTINCT customer_key) AS customers,
                    COUNT(DISTINCT product_key) AS products,
                    COALESCE(AVG(revenue), 0) AS avg_line_value
                FROM fact_sales
            """)).mappings().first()

            trend = connection.execute(text("""
                SELECT
                    d.year,
                    d.month,
                    d.month_name,
                    ROUND(SUM(f.revenue)::numeric, 2) AS revenue
                FROM fact_sales f
                JOIN dim_date d ON f.date_key = d.date_key
                GROUP BY d.year, d.month, d.month_name
                ORDER BY d.year, d.month
            """)).mappings().all()

            top = connection.execute(text("""
                SELECT
                    p.product_name,
                    ROUND(SUM(f.revenue)::numeric, 2) AS revenue,
                    SUM(f.quantity) AS quantity
                FROM fact_sales f
                JOIN dim_product p
                    ON f.product_key = p.product_key
                GROUP BY p.product_name
                ORDER BY revenue DESC
                LIMIT 8
            """)).mappings().all()

        return {
            "kpis": dict(result),
            "monthly_sales": [dict(row) for row in trend],
            "top_products": [dict(row) for row in top]
        }

    except Exception:
        logger.exception("Overview query failed")
        raise HTTPException(
            status_code=503,
            detail="Could not read warehouse data. Check database and table setup."
        )


@app.get("/api/mining")
def mining():

    try:
        return run_all()

    except Exception:
        logger.exception("Data mining execution failed")
        raise HTTPException(
            status_code=500,
            detail="Data mining failed. Check Render runtime logs."
        )


@app.get("/api/data-quality")
def quality():

    if not SOURCE_FILE.is_file():
        raise HTTPException(
            status_code=500,
            detail="Online Retail.xlsx is missing. Ensure the data folder is committed to GitHub."
        )

    try:
        df = read_source(SOURCE_FILE)

        required = {"invoice_id", "product_id"}

        if not required.issubset(df.columns):
            raise ValueError(
                f"Workbook is missing required fields: {sorted(required - set(df.columns))}"
            )

        return {
            "source_file": SOURCE_FILE.name,
            "rows": int(len(df)),
            "columns": list(df.columns),
            "missing_values": {
                str(column): int(count)
                for column, count in df.isna().sum().items()
            },
            "duplicate_invoice_product_rows": int(
                df.duplicated(
                    ["invoice_id", "product_id"]
                ).sum()
            )
        }

    except Exception:
        logger.exception("Data quality analysis failed")
        raise HTTPException(
            status_code=500,
            detail="Data quality analysis failed. Check Render runtime logs."
        )

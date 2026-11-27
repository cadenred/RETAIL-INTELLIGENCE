
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from backend.db import engine, Base
from backend import models
from mining.algorithms import run_all, clear_analysis_cache
from etl.pipeline import prepare, load, read_source


app = FastAPI(
    title="Retail Intelligence API",
    version="1.0.0",
    description="ELEC 411 retail data warehouse and data mining prototype"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": engine.dialect.name
        }

    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.post("/api/etl/run")
def run_etl():
    path = Path(__file__).resolve().parents[1] / "data" / "Online Retail.xlsx"

    try:
        result = load(prepare(path))

        # New warehouse data means previous mining results are stale.
        clear_analysis_cache()

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
                    ROUND(SUM(f.revenue), 2) AS revenue
                FROM fact_sales f
                JOIN dim_date d ON f.date_key = d.date_key
                GROUP BY d.year, d.month, d.month_name
                ORDER BY d.year, d.month
            """)).mappings().all()

            top = connection.execute(text("""
                SELECT
                    p.product_name,
                    ROUND(SUM(f.revenue), 2) AS revenue,
                    SUM(f.quantity) AS quantity
                FROM fact_sales f
                JOIN dim_product p ON f.product_key = p.product_key
                GROUP BY p.product_name
                ORDER BY revenue DESC
                LIMIT 8
            """)).mappings().all()

        return {
            "kpis": dict(result),
            "monthly_sales": [dict(row) for row in trend],
            "top_products": [dict(row) for row in top]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/mining")
def mining():
    try:
        return run_all()

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Data mining failed: {str(e)}"
        )


@app.get("/api/data-quality")
def quality():
    path = Path(__file__).resolve().parents[1] / "data" / "Online Retail.xlsx"

    try:
        df = read_source(path)

        return {
            "source_file": path.name,
            "rows": len(df),
            "columns": list(df.columns),
            "missing_values": {
                column: int(count)
                for column, count in df.isna().sum().items()
            },
            "duplicate_invoice_product_rows": int(
                df.duplicated(["invoice_id", "product_id"]).sum()
            )
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Data quality check failed: {str(e)}"
        )

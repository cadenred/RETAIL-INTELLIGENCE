import json
import logging
import math
import os
import sqlite3
import tempfile
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openpyxl import load_workbook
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

# The report is stable until the source workbook changes or the service restarts.
# Keep only one small JSON-compatible report in memory.
_quality_cache = None
_quality_lock = threading.Lock()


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
    global _quality_cache

    if not SOURCE_FILE.is_file():
        raise HTTPException(
            status_code=500,
            detail="Source workbook is missing from the deployment."
        )

    try:
        result = load(prepare(SOURCE_FILE))
        clear_analysis_cache()

        with _quality_lock:
            _quality_cache = None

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


def _is_missing(value):
    """Match the source report's treatment of blank Excel cells."""
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return False


@app.get("/api/data-quality")
def quality():
    global _quality_cache

    # Serialize report generation so simultaneous page loads do not each
    # open and scan the workbook independently.
    with _quality_lock:
        if _quality_cache is not None:
            return _quality_cache

        if not SOURCE_FILE.is_file():
            raise HTTPException(
                status_code=500,
                detail="Online Retail.xlsx is missing. Ensure the data folder is committed to GitHub."
            )

        workbook = None
        connection = None
        db_path = None

        try:
            # Use a disk-backed SQLite table for duplicate detection instead
            # of keeping a large Pandas DataFrame/set in process memory.
            fd, db_path = tempfile.mkstemp(prefix="retail-quality-", suffix=".sqlite")
            os.close(fd)

            connection = sqlite3.connect(db_path)
            connection.execute("PRAGMA journal_mode=OFF")
            connection.execute("PRAGMA synchronous=OFF")
            connection.execute("PRAGMA temp_store=FILE")
            connection.execute("PRAGMA cache_size=-2000")
            connection.execute("""
                CREATE TABLE seen_pairs (
                    pair_key TEXT PRIMARY KEY
                ) WITHOUT ROWID
            """)

            # Read the workbook in streaming mode; do not construct a DataFrame.
            workbook = load_workbook(
                SOURCE_FILE,
                read_only=True,
                data_only=True
            )
            sheet = workbook.worksheets[0]
            rows = sheet.iter_rows(values_only=True)
            headers = next(rows, None)

            if not headers:
                raise ValueError("The source workbook is empty.")

            rename = {
                "InvoiceNo": "invoice_id",
                "StockCode": "product_id",
                "Description": "product_name",
                "Quantity": "quantity",
                "InvoiceDate": "invoice_date",
                "UnitPrice": "unit_price",
                "CustomerID": "customer_id",
                "Country": "store_id",
            }

            columns = [
                rename.get(str(header), str(header)) if header is not None else ""
                for header in headers
            ]

            required = {"invoice_id", "product_id"}
            missing_required = required.difference(columns)
            if missing_required:
                raise ValueError(
                    "Workbook is missing required fields: "
                    f"{sorted(missing_required)}"
                )

            invoice_index = columns.index("invoice_id")
            product_index = columns.index("product_id")

            missing_counts = {column: 0 for column in columns}
            duplicate_count = 0
            row_count = 0
            pending_keys = []

            insert_sql = "INSERT OR IGNORE INTO seen_pairs (pair_key) VALUES (?)"

            for row in rows:
                values = list(row)

                # Ignore completely blank worksheet rows, as read_excel does.
                if all(_is_missing(value) for value in values):
                    continue

                if len(values) < len(columns):
                    values.extend([None] * (len(columns) - len(values)))
                elif len(values) > len(columns):
                    values = values[:len(columns)]

                row_count += 1

                for index, column in enumerate(columns):
                    if _is_missing(values[index]):
                        missing_counts[column] += 1

                # JSON preserves value types while providing a stable SQLite key.
                pair_key = json.dumps(
                    [values[invoice_index], values[product_index]],
                    ensure_ascii=False,
                    default=str,
                    separators=(",", ":")
                )
                pending_keys.append((pair_key,))

                # Batch writes to SQLite to reduce per-row overhead.
                if len(pending_keys) >= 2000:
                    before = connection.total_changes
                    connection.executemany(insert_sql, pending_keys)
                    inserted = connection.total_changes - before
                    duplicate_count += len(pending_keys) - inserted
                    connection.commit()
                    pending_keys.clear()

            if pending_keys:
                before = connection.total_changes
                connection.executemany(insert_sql, pending_keys)
                inserted = connection.total_changes - before
                duplicate_count += len(pending_keys) - inserted
                connection.commit()

            report = {
                "source_file": SOURCE_FILE.name,
                "rows": int(row_count),
                "columns": columns,
                "missing_values": {
                    str(column): int(count)
                    for column, count in missing_counts.items()
                },
                "duplicate_invoice_product_rows": int(duplicate_count)
            }

            _quality_cache = report
            logger.info(
                "Data quality report completed: %s source rows; %s duplicate invoice/product rows",
                row_count,
                duplicate_count
            )
            return report

        except HTTPException:
            raise

        except Exception:
            logger.exception("Data quality analysis failed")
            raise HTTPException(
                status_code=500,
                detail="Data quality analysis failed. Check Render runtime logs."
            )

        finally:
            if workbook is not None:
                workbook.close()

            if connection is not None:
                connection.close()

            if db_path and os.path.exists(db_path):
                try:
                    os.remove(db_path)
                except OSError:
                    logger.warning("Could not remove temporary quality database: %s", db_path)

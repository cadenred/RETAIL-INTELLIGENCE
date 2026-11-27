"""Retail data mining: Apriori association rules and evaluated K-means RFM segmentation.

Performance-conscious version for a small hosted API instance:
- Apriori is bounded to itemsets of at most three products.
- The 100-product candidate limit is retained for consistency with the dashboard.
- Silhouette evaluation uses a reproducible sample.
- Expensive analysis is not run while holding the cache lock.
"""

import threading
import time

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text

from backend.db import engine

_CACHE_TTL_SECONDS = 900
_cache_lock = threading.Lock()
_analysis_lock = threading.Lock()
_cached_result = None
_cache_created_at = 0.0


def clear_analysis_cache():
    """Clear cached mining results after the warehouse is reloaded."""
    global _cached_result, _cache_created_at
    with _cache_lock:
        _cached_result = None
        _cache_created_at = 0.0


def fetch_lines():
    """Fetch only the columns needed by the mining algorithms."""
    query = text("""
        SELECT
            f.invoice_id,
            c.customer_id,
            d.full_date,
            p.product_id,
            p.product_name,
            f.quantity,
            f.revenue
        FROM fact_sales f
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
    """)
    with engine.connect() as connection:
        return pd.read_sql_query(query, connection)


def _empty_basket_result(min_support, min_confidence, transactions=0, products=0):
    return {
        "rules": [],
        "itemsets": [],
        "transactions": int(transactions),
        "candidate_products": int(products),
        "candidate_limit": 100,
        "max_itemset_length": 3,
        "min_support": min_support,
        "min_confidence": min_confidence,
    }


def market_basket(df, min_support=0.025, min_confidence=0.25):
    """Discover frequent itemsets and positive product associations."""
    if df.empty:
        return _empty_basket_result(min_support, min_confidence)

    usable = df.dropna(subset=["invoice_id", "product_name"])
    if usable.empty:
        return _empty_basket_result(min_support, min_confidence)

    popular = usable["product_name"].value_counts().head(100).index
    subset = usable[usable["product_name"].isin(popular)]

    basket = (
        subset.assign(present=1)
        .pivot_table(
            index="invoice_id",
            columns="product_name",
            values="present",
            aggfunc="max",
            fill_value=0,
        )
        .astype(bool)
    )

    if basket.empty or basket.shape[1] < 2:
        return _empty_basket_result(
            min_support, min_confidence, len(basket), basket.shape[1]
        )

    # Bound the search to pairs and triples to avoid explosive candidate growth.
    frequent = apriori(
        basket,
        min_support=min_support,
        use_colnames=True,
        max_len=3,
        low_memory=True,
    )

    if frequent.empty:
        return _empty_basket_result(
            min_support, min_confidence, len(basket), basket.shape[1]
        )

    rules = association_rules(
        frequent,
        metric="confidence",
        min_threshold=min_confidence,
    )
    rules = rules[rules["lift"] > 1].copy()
    rules = rules.sort_values(
        ["lift", "confidence", "support"], ascending=False
    ).head(30)

    output_rules = []
    for rule in rules.to_dict("records"):
        output_rules.append({
            "antecedents": sorted(list(rule["antecedents"])),
            "consequents": sorted(list(rule["consequents"])),
            "support": round(float(rule["support"]), 4),
            "confidence": round(float(rule["confidence"]), 4),
            "lift": round(float(rule["lift"]), 4),
            "recommendation": (
                "Consider product bundling, cross-selling, "
                "or placing these products together."
            ),
        })

    top_itemsets = frequent.nlargest(30, "support")
    itemsets = [
        {
            "items": sorted(list(row["itemsets"])),
            "support": round(float(row["support"]), 4),
        }
        for _, row in top_itemsets.iterrows()
    ]

    return {
        "rules": output_rules,
        "itemsets": itemsets,
        "transactions": int(len(basket)),
        "candidate_products": int(basket.shape[1]),
        "candidate_limit": 100,
        "max_itemset_length": 3,
        "min_support": min_support,
        "min_confidence": min_confidence,
    }


def describe_segment(avg_recency, avg_frequency, avg_spend):
    """Assign an interpretable business description to a cluster."""
    if avg_spend >= 10000 and avg_frequency >= 10:
        return {
            "name": "VIP Customers",
            "description": "Exceptionally valuable customers with substantial purchasing activity.",
            "strategy": "Prioritise retention, personalised service and premium offers.",
        }
    if avg_spend >= 5000:
        return {
            "name": "High-Value Customers",
            "description": "Customers with substantial historical spending.",
            "strategy": "Encourage repeat purchases through loyalty rewards and cross-selling.",
        }
    if avg_recency >= 180 and avg_frequency <= 2:
        return {
            "name": "At-Risk Customers",
            "description": "Customers who have not purchased recently and have limited order history.",
            "strategy": "Test targeted re-engagement campaigns and monitor responses.",
        }
    if avg_frequency >= 8:
        return {
            "name": "Frequent Customers",
            "description": "Customers who place orders regularly.",
            "strategy": "Encourage larger baskets and reward continued engagement.",
        }
    if avg_recency <= 30:
        return {
            "name": "Recently Active Customers",
            "description": "Customers with recent purchasing activity.",
            "strategy": "Encourage repeat purchases and complementary product recommendations.",
        }
    return {
        "name": "Regular Customers",
        "description": "Customers with moderate historical purchasing activity.",
        "strategy": "Increase purchase frequency and average order value.",
    }


def customer_segments(df):
    """Evaluate K values with sampled silhouette scoring and fit the best model."""
    if df.empty:
        return {
            "segments": [], "silhouette_score": None, "customers": 0,
            "cluster_count": 0, "candidate_scores": [],
        }

    data = df.dropna(subset=["customer_id", "invoice_id", "full_date"]).copy()
    if data.empty:
        return {
            "segments": [], "silhouette_score": None, "customers": 0,
            "cluster_count": 0, "candidate_scores": [],
        }

    data["full_date"] = pd.to_datetime(data["full_date"])
    data["revenue"] = pd.to_numeric(data["revenue"], errors="coerce").fillna(0)
    today = data["full_date"].max() + pd.Timedelta(days=1)

    customers = (
        data.groupby("customer_id")
        .agg(
            last_purchase=("full_date", "max"),
            frequency=("invoice_id", "nunique"),
            monetary=("revenue", "sum"),
        )
        .reset_index()
    )
    customers["recency"] = (today - customers["last_purchase"]).dt.days
    customers["monetary"] = customers["monetary"].clip(lower=0)

    features = customers[["recency", "frequency", "monetary"]].copy()
    features["monetary"] = np.log1p(features["monetary"])

    if len(customers) < 3:
        return {
            "segments": [], "silhouette_score": None,
            "customers": len(customers), "cluster_count": 0,
            "candidate_scores": [],
            "note": "At least three customers are required.",
        }

    scaled = StandardScaler().fit_transform(features)
    max_k = min(7, len(customers) - 1)
    candidate_scores = []
    best_model = None
    best_k = None
    best_score = -1.0

    for k in range(2, max_k + 1):
        model = KMeans(
            n_clusters=k,
            random_state=411,
            n_init=5,
            max_iter=150,
        )
        labels = model.fit_predict(scaled)
        if len(np.unique(labels)) < 2:
            continue

        score = silhouette_score(
            scaled,
            labels,
            sample_size=min(1000, len(customers)),
            random_state=411,
        )
        candidate_scores.append({
            "k": int(k),
            "silhouette_score": round(float(score), 4),
        })
        if score > best_score:
            best_score = score
            best_k = k
            best_model = model

    if best_model is None:
        return {
            "segments": [], "silhouette_score": None,
            "customers": len(customers), "cluster_count": 0,
            "candidate_scores": candidate_scores,
        }

    customers["cluster"] = best_model.labels_
    summaries = []

    for cluster_id, group in customers.groupby("cluster"):
        avg_recency = float(group["recency"].mean())
        avg_frequency = float(group["frequency"].mean())
        avg_spend = float(group["monetary"].mean())
        total_revenue = float(group["monetary"].sum())
        profile = describe_segment(avg_recency, avg_frequency, avg_spend)

        summaries.append({
            "cluster": int(cluster_id),
            "name": profile["name"],
            "description": profile["description"],
            "strategy": profile["strategy"],
            "customers": int(len(group)),
            "avg_recency_days": round(avg_recency, 1),
            "avg_orders": round(avg_frequency, 2),
            "avg_spend": round(avg_spend, 2),
            "total_revenue": round(total_revenue, 2),
        })

    summaries.sort(key=lambda item: item["total_revenue"], reverse=True)
    return {
        "segments": summaries,
        "silhouette_score": round(float(best_score), 4),
        "customers": int(len(customers)),
        "cluster_count": int(best_k),
        "candidate_scores": candidate_scores,
        "selected_k": int(best_k),
        "feature_definition": (
            "Recency in days, distinct invoice frequency, "
            "and log-transformed monetary spend. "
            "Features are standardised before clustering."
        ),
        "evaluation_method": (
            "Candidate K values are compared using silhouette score "
            "on a reproducible sample of up to 1,000 customers. "
            "The highest-scoring candidate is selected."
        ),
    }


def run_all(force_refresh=False):
    """Run both algorithms once, then reuse completed results for 15 minutes."""
    global _cached_result, _cache_created_at

    with _cache_lock:
        cache_is_valid = (
            _cached_result is not None
            and time.monotonic() - _cache_created_at < _CACHE_TTL_SECONDS
        )
        if cache_is_valid and not force_refresh:
            return _cached_result

    # Prevent concurrent requests from launching duplicate expensive analyses.
    with _analysis_lock:
        with _cache_lock:
            cache_is_valid = (
                _cached_result is not None
                and time.monotonic() - _cache_created_at < _CACHE_TTL_SECONDS
            )
            if cache_is_valid and not force_refresh:
                return _cached_result

        df = fetch_lines()
        result = {
            "market_basket": market_basket(df),
            "customer_segmentation": customer_segments(df),
        }

        with _cache_lock:
            _cached_result = result
            _cache_created_at = time.monotonic()
        return result

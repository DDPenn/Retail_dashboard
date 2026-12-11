from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st


DATASET_PARQUET = Path("retail_transactions.parquet")
DATASET_CSV = Path("retail_transactions.csv")


def _dataset_signature() -> tuple[tuple[str, int], ...]:
    """Return a cache key that changes whenever an available dataset is updated."""
    return tuple(
        (str(path), path.stat().st_mtime_ns)
        for path in (DATASET_PARQUET, DATASET_CSV)
        if path.exists()
    )


@dataclass
class FilterState:
    stores: list[str]
    brands: list[str]
    categories: list[str]
    customer_cities: list[str]
    genders: list[str]
    age_ranges: list[str]
    date_start: pd.Timestamp
    date_end: pd.Timestamp


def load_data() -> pd.DataFrame:
    """Load the latest dataset and add helper columns used by the dashboard."""
    return _load_data(_dataset_signature())


@st.cache_data(show_spinner=False)
def _load_data(_signature: tuple[tuple[str, int], ...]) -> pd.DataFrame:
    """Load dataset from parquet/csv and add helper columns used by the dashboard."""
    if DATASET_PARQUET.exists():
        df = pd.read_parquet(DATASET_PARQUET)
    elif DATASET_CSV.exists():
        df = pd.read_csv(DATASET_CSV)
    else:
        raise FileNotFoundError(
            "Dataset not found. Expected retail_transactions.parquet or retail_transactions.csv in project root."
        )

    if "transaction_date" in df.columns:
        df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")

    if "customer_age" in df.columns:
        bins = [0, 24, 34, 44, 54, 64, 120]
        labels = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
        df["age_range"] = pd.cut(
            df["customer_age"], bins=bins, labels=labels, include_lowest=True
        )
        df["age_range"] = df["age_range"].astype("string").fillna("Unknown")
    else:
        df["age_range"] = "Unknown"

    # Normalize store_id for online rows and null values.
    if "store_id" in df.columns:
        df["store_id"] = df["store_id"].fillna("E_COMMERCE")

    for col in [
        "brand",
        "category",
        "customer_city",
        "customer_gender",
        "discount_type",
        "payment_method",
    ]:
        if col in df.columns:
            df[col] = df[col].astype("string").fillna("Unknown")

    return df


def render_primary_filters(df: pd.DataFrame, key_prefix: str = "global") -> FilterState:
    """Render BI filters requested by the user and return selected values."""
    min_date = df["transaction_date"].min().date()
    max_date = df["transaction_date"].max().date()

    with st.sidebar:
        st.subheader("Filters")
        stores = st.multiselect(
            "Store ID",
            options=sorted(df["store_id"].dropna().unique().tolist()),
            key=f"{key_prefix}_stores",
        )
        brands = st.multiselect(
            "Brand",
            options=sorted(df["brand"].dropna().unique().tolist()),
            key=f"{key_prefix}_brands",
        )
        categories = st.multiselect(
            "Category",
            options=sorted(df["category"].dropna().unique().tolist()),
            key=f"{key_prefix}_categories",
        )
        customer_cities = st.multiselect(
            "Customer City",
            options=sorted(df["customer_city"].dropna().unique().tolist()),
            key=f"{key_prefix}_cities",
        )

        with st.expander("Customer View", expanded=False):
            genders = st.multiselect(
                "Gender",
                options=sorted(df["customer_gender"].dropna().unique().tolist()),
                key=f"{key_prefix}_genders",
            )
            age_ranges = st.multiselect(
                "Age Range",
                options=sorted(df["age_range"].dropna().unique().tolist()),
                key=f"{key_prefix}_age_ranges",
            )

        date_start, date_end = st.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key=f"{key_prefix}_date",
        )

        st.caption("Use filters to update all KPIs, charts and table views.")

    return FilterState(
        stores=stores,
        brands=brands,
        categories=categories,
        customer_cities=customer_cities,
        genders=genders,
        age_ranges=age_ranges,
        date_start=pd.Timestamp(date_start),
        date_end=pd.Timestamp(date_end),
    )


def apply_filters(df: pd.DataFrame, filters: FilterState) -> pd.DataFrame:
    """Filter dataset according to selected dashboard filters."""
    mask = (df["transaction_date"] >= filters.date_start) & (
        df["transaction_date"] <= filters.date_end
    )

    if filters.stores:
        mask &= df["store_id"].isin(filters.stores)
    if filters.brands:
        mask &= df["brand"].isin(filters.brands)
    if filters.categories:
        mask &= df["category"].isin(filters.categories)
    if filters.customer_cities:
        mask &= df["customer_city"].isin(filters.customer_cities)
    if filters.genders:
        mask &= df["customer_gender"].isin(filters.genders)
    if filters.age_ranges:
        mask &= df["age_range"].isin(filters.age_ranges)

    return df.loc[mask].copy()

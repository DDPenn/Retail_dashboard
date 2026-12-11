import io

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard_utils import apply_filters, load_data, render_primary_filters

st.set_page_config(page_title="Deep Dive", page_icon=":microscope:", layout="wide")
st.title("Deep Dive")

raw_df = load_data()
filters = render_primary_filters(raw_df, key_prefix="deep")
df = apply_filters(raw_df, filters)

if df.empty:
    st.warning("No data available for selected filters.")
    st.stop()

st.subheader("Granular KPIs")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Revenue", f"EUR {df['total_amount'].sum():,.0f}")
col2.metric("Rows", f"{len(df):,}")
col3.metric("Avg Quantity", f"{df['quantity'].mean():.2f}")
col4.metric("Avg Discount", f"EUR {df['discount_value'].mean():.2f}")

st.divider()

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    brand_store = (
        df.groupby(["store_id", "brand"], as_index=False)["total_amount"]
        .sum()
        .sort_values("total_amount", ascending=False)
        .head(30)
    )
    fig_brand_store = px.treemap(
        brand_store,
        path=["store_id", "brand"],
        values="total_amount",
        title="Store > Brand Revenue Tree",
    )
    st.plotly_chart(fig_brand_store, use_container_width=True)

with chart_col2:
    ts_split = (
        df.groupby(
            [pd.Grouper(key="transaction_date", freq="W"), "channel"], as_index=False
        )["total_amount"]
        .sum()
        .rename(columns={"transaction_date": "week"})
    )
    fig_ts = px.area(
        ts_split,
        x="week",
        y="total_amount",
        color="channel",
        title="Weekly Revenue by Channel",
    )
    st.plotly_chart(fig_ts, use_container_width=True)

st.subheader("Spreadsheet View")
visible_cols = [
    "transaction_date",
    "store_id",
    "channel",
    "brand",
    "category",
    "product_name",
    "customer_id",
    "customer_city",
    "customer_gender",
    "age_range",
    "quantity",
    "unit_price",
    "discount_type",
    "discount_value",
    "total_amount",
    "payment_method",
    "delivery_status",
]

missing = [c for c in visible_cols if c not in df.columns]
if missing:
    st.error(f"Dataset is missing expected columns: {', '.join(missing)}")
    st.stop()

st.dataframe(
    df[visible_cols].sort_values("transaction_date", ascending=False),
    use_container_width=True,
    hide_index=True,
    height=520,
)

csv_buffer = io.StringIO()
df[visible_cols].to_csv(csv_buffer, index=False)
st.download_button(
    label="Download filtered data as CSV",
    data=csv_buffer.getvalue(),
    file_name="retail_filtered_view.csv",
    mime="text/csv",
)

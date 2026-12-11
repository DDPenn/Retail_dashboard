import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard_utils import apply_filters, load_data, render_primary_filters

st.set_page_config(
    page_title="Executive Summary",
    page_icon=":chart_with_upwards_trend:",
    layout="wide",
)
st.title("Executive Summary")

raw_df = load_data()
filters = render_primary_filters(raw_df, key_prefix="exec")
df = apply_filters(raw_df, filters)

if df.empty:
    st.warning("No data available for selected filters.")
    st.stop()


def format_compact_currency(amount: float) -> str:
    """Format a currency amount for compact KPI display."""
    if amount >= 1_000_000_000:
        return f"EUR {amount / 1_000_000_000:.2f}B"
    if amount >= 1_000_000:
        return f"EUR {amount / 1_000_000:.1f}M"
    if amount >= 1_000:
        return f"EUR {amount / 1_000:.1f}K"
    return f"EUR {amount:,.0f}"


revenue = float(df["total_amount"].sum())
transactions = int(len(df))
avg_ticket = float(df["total_amount"].mean())
unique_customers = int(df["customer_id"].nunique())

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Revenue", format_compact_currency(revenue))
kpi2.metric("Transactions", f"{transactions:,}")
kpi3.metric("Avg Ticket", f"EUR {avg_ticket:,.2f}")
kpi4.metric("Unique Customers", f"{unique_customers:,}")

st.divider()

st.subheader("Timeline")
hue_options = {
    "None (single line)": None,
    "Store": "store_id",
    "Brand": "brand",
    "Category": "category",
    "Customer City": "customer_city",
    "Channel": "channel",
}
selected_hue_label = st.selectbox(
    "Group trend by",
    options=list(hue_options.keys()),
    index=1 if len(filters.stores) > 1 else 0,
)
selected_hue = hue_options[selected_hue_label]

if selected_hue:
    top_groups = (
        df.groupby(selected_hue, as_index=False)["total_amount"]
        .sum()
        .sort_values("total_amount", ascending=False)
        .head(12)[selected_hue]
        .tolist()
    )
    chart_df = df.copy()
    chart_df[selected_hue] = chart_df[selected_hue].where(
        chart_df[selected_hue].isin(top_groups), "Other"
    )

    trend_df = (
        chart_df.groupby(
            [pd.Grouper(key="transaction_date", freq="ME"), selected_hue],
            as_index=False,
        )["total_amount"]
        .sum()
        .reset_index()
        .rename(columns={"transaction_date": "month", "total_amount": "revenue"})
    )
    trend_chart = px.line(
        trend_df,
        x="month",
        y="revenue",
        color=selected_hue,
        markers=True,
        title=f"Monthly Revenue Trend by {selected_hue_label}",
    )
else:
    trend_df = (
        df.groupby(pd.Grouper(key="transaction_date", freq="ME"))
        .agg(revenue=("total_amount", "sum"))
        .reset_index()
        .rename(columns={"transaction_date": "month"})
    )
    trend_chart = px.line(
        trend_df,
        x="month",
        y="revenue",
        markers=True,
        title="Monthly Revenue Trend",
    )

trend_chart.update_layout(yaxis_title="Revenue", xaxis_title="Month")
st.plotly_chart(trend_chart, use_container_width=True)

left, right = st.columns(2)

with left:
    store_revenue = (
        df.groupby("store_id", as_index=False)["total_amount"]
        .sum()
        .sort_values("total_amount", ascending=False)
    )
    fig_store = px.bar(
        store_revenue, x="store_id", y="total_amount", title="Revenue by Store"
    )
    st.plotly_chart(fig_store, use_container_width=True)

    category_revenue = (
        df.groupby("category", as_index=False)["total_amount"]
        .sum()
        .sort_values("total_amount", ascending=False)
    )
    fig_cat = px.bar(
        category_revenue, x="category", y="total_amount", title="Revenue by Category"
    )
    fig_cat.update_xaxes(tickangle=-35)
    st.plotly_chart(fig_cat, use_container_width=True)

with right:
    brand_revenue = (
        df.groupby("brand", as_index=False)["total_amount"]
        .sum()
        .sort_values("total_amount", ascending=False)
        .head(15)
    )
    fig_brand = px.bar(
        brand_revenue, x="brand", y="total_amount", title="Top 15 Brands by Revenue"
    )
    fig_brand.update_xaxes(tickangle=-35)
    st.plotly_chart(fig_brand, use_container_width=True)

    customer_city = (
        df.groupby("customer_city", as_index=False)["total_amount"]
        .sum()
        .sort_values("total_amount", ascending=False)
        .head(15)
    )
    fig_city = px.bar(
        customer_city,
        x="customer_city",
        y="total_amount",
        title="Top 15 Customer Cities",
    )
    fig_city.update_xaxes(tickangle=-35)
    st.plotly_chart(fig_city, use_container_width=True)

st.subheader("Interactive Breakdown Charts")
focus_dimension = st.radio(
    "Focus dimension (button selection)",
    options=[
        "store_id",
        "brand",
        "category",
        "customer_city",
        "customer_gender",
        "age_range",
        "channel",
    ],
    horizontal=True,
)

focus_values_available = sorted(
    df[focus_dimension].dropna().astype(str).unique().tolist()
)
selected_focus_values = st.multiselect(
    f"Select {focus_dimension} values (optional)",
    options=focus_values_available,
    default=[],
    help="When selected, all charts in this section are filtered to these values.",
)

section_df = df.copy()
if selected_focus_values:
    section_df = section_df[
        section_df[focus_dimension].astype(str).isin(selected_focus_values)
    ]

if section_df.empty:
    st.info("No data for selected values in this section.")
else:
    ctrl1, ctrl2, ctrl3 = st.columns(3)
    with ctrl1:
        breakdown_metric_label = st.selectbox(
            "Metric",
            options=["Revenue", "Transactions", "Avg Ticket"],
            index=0,
        )
    with ctrl2:
        color_candidates = [
            "None",
            "channel",
            "customer_gender",
            "age_range",
            "store_id",
            "brand",
            "category",
            "customer_city",
        ]
        color_options = [
            opt for opt in color_candidates if opt == "None" or opt != focus_dimension
        ]
        color_by = st.selectbox("Color by", options=color_options, index=0)
    with ctrl3:
        top_n = st.slider("Top N groups", min_value=5, max_value=30, value=15, step=1)

    if breakdown_metric_label == "Revenue":
        base_df = (
            section_df.groupby(focus_dimension, as_index=False)["total_amount"]
            .sum()
            .sort_values("total_amount", ascending=False)
            .head(top_n)
        )
        y_col = "total_amount"
        y_title = "Revenue"
    elif breakdown_metric_label == "Transactions":
        base_df = (
            section_df.groupby(focus_dimension, as_index=False)["transaction_id"]
            .count()
            .rename(columns={"transaction_id": "transactions"})
            .sort_values("transactions", ascending=False)
            .head(top_n)
        )
        y_col = "transactions"
        y_title = "Transactions"
    else:
        base_df = (
            section_df.groupby(focus_dimension, as_index=False)["total_amount"]
            .mean()
            .rename(columns={"total_amount": "avg_ticket"})
            .sort_values("avg_ticket", ascending=False)
            .head(top_n)
        )
        y_col = "avg_ticket"
        y_title = "Avg Ticket"

    if color_by == "None":
        fig_breakdown = px.bar(
            base_df,
            x=focus_dimension,
            y=y_col,
            title=f"{breakdown_metric_label} by {focus_dimension}",
        )
    else:
        if breakdown_metric_label == "Revenue":
            color_df = (
                section_df.groupby([focus_dimension, color_by], as_index=False)[
                    "total_amount"
                ]
                .sum()
                .rename(columns={"total_amount": "metric_value"})
            )
        elif breakdown_metric_label == "Transactions":
            color_df = (
                section_df.groupby([focus_dimension, color_by], as_index=False)[
                    "transaction_id"
                ]
                .count()
                .rename(columns={"transaction_id": "metric_value"})
            )
        else:
            color_df = (
                section_df.groupby([focus_dimension, color_by], as_index=False)[
                    "total_amount"
                ]
                .mean()
                .rename(columns={"total_amount": "metric_value"})
            )

        top_groups = base_df[focus_dimension].tolist()
        color_df = color_df[color_df[focus_dimension].isin(top_groups)]
        fig_breakdown = px.bar(
            color_df,
            x=focus_dimension,
            y="metric_value",
            color=color_by,
            barmode="group",
            title=f"{breakdown_metric_label} by {focus_dimension} split by {color_by}",
        )

    fig_breakdown.update_layout(yaxis_title=y_title, xaxis_title=focus_dimension)
    fig_breakdown.update_xaxes(tickangle=-35)
    st.plotly_chart(fig_breakdown, use_container_width=True)

    extra_top, extra_bottom = st.columns(2)
    with extra_top:
        trend_groups = (
            section_df.groupby(focus_dimension, as_index=False)["total_amount"]
            .sum()
            .sort_values("total_amount", ascending=False)
            .head(min(top_n, 8))[focus_dimension]
            .tolist()
        )
        trend_slice = section_df[section_df[focus_dimension].isin(trend_groups)].copy()
        trend_by_focus = (
            trend_slice.groupby(
                [pd.Grouper(key="transaction_date", freq="ME"), focus_dimension],
                as_index=False,
            )["total_amount"]
            .sum()
            .rename(columns={"transaction_date": "month", "total_amount": "revenue"})
        )
        fig_section_trend = px.line(
            trend_by_focus,
            x="month",
            y="revenue",
            color=focus_dimension,
            markers=True,
            title=f"Monthly Trend split by {focus_dimension}",
        )
        st.plotly_chart(fig_section_trend, use_container_width=True)

    with extra_bottom:
        heatmap_y = "category" if focus_dimension != "category" else "store_id"
        heatmap = px.density_heatmap(
            section_df,
            x=focus_dimension,
            y=heatmap_y,
            z="total_amount",
            histfunc="sum",
            title=f"Revenue Heatmap: {focus_dimension} vs {heatmap_y}",
        )
        heatmap.update_xaxes(tickangle=-35)
        st.plotly_chart(heatmap, use_container_width=True)

    extra_left, extra_right = st.columns(2)
    with extra_left:
        brand_bubble_df = (
            section_df.groupby("brand", as_index=False)
            .agg(
                avgPrice=("unit_price", "mean"),
                avgTotal=("total_amount", "mean"),
                avgDiscount=("discount_value", "mean"),
                totalQty=("quantity", "sum"),
                totalRevenue=("total_amount", "sum"),
                transactions=("transaction_id", "count"),
            )
            .round(2)
        )

        bubble = px.scatter(
            brand_bubble_df,
            x="avgPrice",
            y="avgTotal",
            size="totalQty",
            color="brand",
            hover_data=["avgDiscount", "totalRevenue", "transactions"],
            title="Brand Positioning Bubble: Avg Price vs Avg Transaction Value",
            size_max=60,
        )
        bubble.update_layout(
            xaxis_title="Average Unit Price (market positioning)",
            yaxis_title="Average Total Amount per Transaction (revenue quality)",
            legend_title="Brand",
        )
        st.plotly_chart(bubble, use_container_width=True)

    with extra_right:
        area_df = (
            section_df.groupby(
                [pd.Grouper(key="transaction_date", freq="ME"), "channel"],
                as_index=False,
            )["total_amount"]
            .sum()
            .rename(columns={"transaction_date": "month"})
        )
        area_fig = px.area(
            area_df,
            x="month",
            y="total_amount",
            color="channel",
            title="Revenue by Channel Over Time",
        )
        st.plotly_chart(area_fig, use_container_width=True)

st.subheader("Customer Demographics")
col_a, col_b = st.columns(2)

with col_a:
    gender_counts = df["customer_gender"].value_counts(dropna=False).reset_index()
    gender_counts.columns = ["customer_gender", "count"]
    fig_gender = px.pie(
        gender_counts, names="customer_gender", values="count", title="Gender Split"
    )
    st.plotly_chart(fig_gender, use_container_width=True)

with col_b:
    age_counts = df["age_range"].value_counts(dropna=False).sort_index().reset_index()
    age_counts.columns = ["age_range", "count"]
    fig_age = px.bar(
        age_counts, x="age_range", y="count", title="Age Range Distribution"
    )
    st.plotly_chart(fig_age, use_container_width=True)

st.caption("All visuals are dynamic and update with filters in the sidebar.")

import streamlit as st

st.set_page_config(
    page_title="Retail BI Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
)

st.title("Retail BI Dashboard")
st.write(
    "Use the left sidebar to navigate between pages. "
    "The dashboard includes an Executive Summary and a Deep Dive sheet with dynamic filters."
)

st.info(
    "Pages available:\n"
    "- Executive Summary: top KPIs, trends, and customer insights\n"
    "- Deep Dive: filterable spreadsheet view and granular analysis"
)

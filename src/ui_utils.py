import streamlit as st


def show_header(page_title):
    st.caption(
        '<span style="font-size: 25px">IBM Telco Customer Retention Dashboard</span>',
        unsafe_allow_html=True,
    )
    st.title(page_title)


def show_kpi(grid, label, value, note=None, is_warning=False):
    grid.metric(
        label,
        value,
        delta=note,
        delta_color="inverse" if is_warning else "off",
        delta_arrow="off",
        border=True,
        height="stretch",
    )


def wrap_long_kpi_text():
    st.html(
        """
        <style>
        [data-testid="stMetricValue"] *,
        [data-testid="stMetricDelta"] * {
            white-space: pre-line !important;
            overflow: visible !important;
        }
        [data-testid="stMetricValue"] { line-height: 1.25; }
        [data-testid="stMetricDelta"] { height: auto; border-radius: 10px; }
        </style>
        """
    )

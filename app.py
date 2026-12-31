import streamlit as st

from src.db import KAGGLE_DATASET, TABLE_NAMES, MissingTablesError, load_customers
from src.modeling import score_customers
from src.ui_utils import wrap_long_kpi_text

DEFAULT_USD_MYR = 4.157

st.set_page_config(
    page_title="IBM Telco Customer Retention Dashboard",
    page_icon=":material/analytics:",
    layout="wide",
)
wrap_long_kpi_text()

load_customers = st.cache_data(load_customers, show_spinner="Loading customer data...", max_entries=4)
score_customers = st.cache_data(score_customers, show_spinner="Scoring customer risk...", max_entries=4)


def pick_currency():
    currency = st.sidebar.segmented_control(
        "Display Currency",
        options=["RM", "USD"],
        default="RM",
        required=True,
    )
    if currency == "USD":
        st.sidebar.caption("Original data currency: USD")
        return currency, 1.0

    last_rate = st.session_state.get("manual_rate", DEFAULT_USD_MYR)
    rate = st.sidebar.number_input(
        "USD 1 = RM",
        min_value=1.0,
        max_value=10.0,
        value=last_rate,
        step=0.01,
        format="%.4f",
        key="rate_input",
    )
    st.session_state["manual_rate"] = rate
    return currency, rate


def pick_data_source():
    source = st.radio("Data Source", ["Kaggle Auto-Download", "Manual Upload"])
    if source == "Kaggle Auto-Download":
        if st.button("Refresh from Kaggle", icon=":material/download:", width="stretch"):
            load_customers.clear()
        return "kaggle", None

    files = st.file_uploader(
        "Upload the 5 Telco CSV files or 1 Excel workbook (.xlsx)",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
    )
    return "upload", [(file.name, file.getvalue()) for file in files]


def show_needed_files(missing_tables):
    file_list = "\n".join(f"- `Telco_customer_churn_{table}.csv`" for table in missing_tables)
    st.info(
        f"**Files still needed: {len(missing_tables)} of {len(TABLE_NAMES)}**\n\n{file_list}\n\n"
        "Upload them under **Data & Settings** in the sidebar. "
        f"Download them from [Kaggle](https://www.kaggle.com/datasets/{KAGGLE_DATASET})."
    )


def show_data_summary(audit):
    st.markdown("**Data Summary**")
    st.caption(
        f"Source: {audit['source']}  \n"
        f"Period: {audit['period']}  \n"
        f"Duplicates removed: {audit['duplicates_removed']:,}  \n"
        f"Blank bills filled: {audit['blank_bills_filled']:,}  \n"
        f"Negative bills corrected: {audit['negative_bills_corrected']:,}"
    )
    st.markdown("**SQLite Tables**")
    st.caption("  \n".join(f"{table}: {rows:,} rows" for table, rows in audit["table_rows"].items()))


def add_bill_columns(customers, fx_rate):
    monthly_bill = customers["monthly_charge_clean"] * fx_rate
    return customers.assign(monthly_bill=monthly_bill, lost_bill=monthly_bill * customers["churn_value"])


page = st.navigation(
    {
        "Review & Monitor": [
            st.Page(
                "app_pages/1_executive_overview.py",
                title="Executive Overview",
                icon=":material/dashboard:",
                default=True,
            ),
            st.Page(
                "app_pages/2_loss_reasons.py",
                title="Reasons for Customer Loss",
                icon=":material/troubleshoot:",
            ),
        ],
        "Predict & Act": [
            st.Page(
                "app_pages/3_loss_risk_score.py",
                title="Customer Loss Risk Score",
                icon=":material/psychology:",
            ),
            st.Page(
                "app_pages/4_retention_priority.py",
                title="Retention Priority",
                icon=":material/target:",
            ),
        ],
    }
)


def main():
    currency, fx_rate = pick_currency()
    data_settings = st.sidebar.expander("Data & Settings", icon=":material/settings:")
    with data_settings:
        mode, uploaded_files = pick_data_source()

    if mode == "upload" and not uploaded_files:
        show_needed_files(TABLE_NAMES)
        return

    try:
        customers, audit = load_customers(mode, uploaded_files)
        scored, past = score_customers(customers)
    except MissingTablesError as error:
        show_needed_files(error.missing)
        return
    except Exception as error:
        st.error(f"Could not load the dataset: {error}")
        st.caption(
            "If Kaggle is offline or requires sign-in, download the 5 Telco CSV files manually, "
            "then choose Manual Upload under Data & Settings in the sidebar."
        )
        return

    with data_settings:
        show_data_summary(audit)

    st.session_state["ctx"] = {
        "currency": currency,
        "fx_rate": fx_rate,
        "customers": add_bill_columns(customers, fx_rate),
        "scored": add_bill_columns(scored, fx_rate),
        "past": past,
    }
    page.run()


main()

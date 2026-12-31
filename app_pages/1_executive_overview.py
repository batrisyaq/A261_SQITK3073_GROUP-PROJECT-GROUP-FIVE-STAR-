import streamlit as st

from src.analytics import customer_group_share, overview_kpis, summarise_groups
from src.charts import (
    churn_rate_chart,
    customer_flow_chart,
    group_share_chart,
    length_of_stay_chart,
    status_donut_chart,
)
from src.modeling import NEW_CUSTOMER_MONTHS
from src.ui_utils import show_header, show_kpi

ctx = st.session_state["ctx"]
customers = ctx["customers"]
currency = ctx["currency"]
joined = customers[customers["tenure_months"] <= NEW_CUSTOMER_MONTHS]


def show_kpis():
    kpis = overview_kpis(customers)
    current_customers = kpis["customers"] - kpis["churned"]
    joined_left = joined["churn_value"].sum()

    grid = st.grid(4)
    show_kpi(grid, "Total Customers", f"{kpis['customers']:,}", f"{current_customers:,} current customers")
    show_kpi(
        grid,
        "Overall Customer Loss Rate",
        f"{kpis['churn_rate']:.1%}",
        f"{kpis['churned']:,} customers left",
        is_warning=True,
    )
    show_kpi(
        grid,
        "Join Rate",
        f"{len(joined) / len(customers):.1%}",
        f"{len(joined):,} customers joined\n{joined_left:,} of them already left",
    )
    show_kpi(
        grid,
        "Monthly Revenue Lost",
        f"{currency} {kpis['lost_revenue']:,.0f}",
        f"{kpis['lost_revenue_share']:.1%} of monthly revenue",
        is_warning=True,
    )


def show_status_donut():
    st.subheader("Customer Status")
    status_counts = customers["customer_status"].value_counts()
    st.echarts_chart(status_donut_chart(status_counts), height=320, key="status_donut")


def show_customer_flow():
    st.subheader("Customer Inflow vs Outflow")
    lost_count = customers["churn_value"].sum()
    st.echarts_chart(customer_flow_chart(len(joined), lost_count), height=210, key="customer_flow")


def show_length_of_stay():
    st.subheader("Customers & Loss Rate by Length of Stay")
    groups = summarise_groups(customers, "tenure_band")
    st.echarts_chart(length_of_stay_chart(groups), height=320, key="length_of_stay")


def show_churn_rate(title, column):
    st.subheader(title)
    groups = summarise_groups(customers, column)
    st.echarts_chart(churn_rate_chart(groups, column), height=240, key=f"churn_rate_{column}")


def pick_group(label, column):
    groups = summarise_groups(customers, column)[column].tolist()
    return st.selectbox(label, ["All"] + groups, index=1)


def show_customer_group():
    st.subheader("Customer Group Share")
    filter_area, chart_area = st.columns([1, 2.5], gap="large")
    with filter_area:
        contract = pick_group("Contract Type", "contract")
        internet_type = pick_group("Internet Type", "internet_type")
    with chart_area:
        shares = customer_group_share(customers, contract, internet_type)
        st.echarts_chart(group_share_chart(shares), height=240, key="group_share")


def show_customer_records():
    statuses = ["All", "Stayed", "Lost", "Newly Joined"]
    status = st.segmented_control("Filter Status", statuses, default="All", required=True)
    records = customers
    if status != "All":
        original_status = "Churned" if status == "Lost" else status
        records = records[records["customer_status"] == original_status]

    column_labels = {
        "customer_id": "Customer ID",
        "customer_status": "Status",
        "city": "City",
        "tenure_months": "Stay (m)",
        "contract": "Contract",
        "internet_type": "Internet Type",
        "monthly_bill": st.column_config.NumberColumn(f"Monthly Bill ({currency})", format="%.2f"),
        "churn_category": "Main Reason Group",
        "churn_reason": "Specific Reason",
    }
    st.caption(f"Showing {len(records):,} records")
    display_records = records[list(column_labels)].copy()
    display_records["customer_status"] = display_records["customer_status"].replace({"Churned": "Lost"})
    st.dataframe(display_records, hide_index=True, column_config=column_labels)


show_header("Executive Overview")
show_kpis()

left, right = st.columns([1, 1.35], gap="large")
with left:
    show_status_donut()
with right:
    show_length_of_stay()

left, right = st.columns(2, gap="large")
with left:
    show_churn_rate("Loss Rate by Contract Type", "contract")
with right:
    show_churn_rate("Loss Rate by Internet Type", "internet_type")

show_customer_flow()
show_customer_group()

with st.expander("More Details"):
    show_customer_records()

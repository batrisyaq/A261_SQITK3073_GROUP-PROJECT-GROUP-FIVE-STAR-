import streamlit as st

from src.charts import condition_chart, risk_level_chart, risk_score_chart
from src.modeling import (
    HIGH_RISK_LEVELS,
    RISK_LEVELS,
    compare_conditions,
    get_risk_level,
    summarise_risk_levels,
    summarise_scores,
)
from src.ui_utils import show_header, show_kpi

ctx = st.session_state["ctx"]
customers = ctx["customers"]
currency = ctx["currency"]
scored = ctx["scored"]
past = ctx["past"]
high_risk = scored[scored["risk_level"].isin(HIGH_RISK_LEVELS)]


def show_kpis():
    revenue_at_risk = high_risk["monthly_bill"].sum()
    revenue_share = revenue_at_risk / scored["monthly_bill"].sum()
    newly_joined = (customers["customer_status"] == "Newly Joined").sum()

    grid = st.grid(3)
    show_kpi(
        grid,
        "High & Very High Risk Customers",
        f"{len(high_risk):,}",
        f"out of {len(scored):,} stayed customers",
        is_warning=True,
    )
    show_kpi(
        grid,
        "Monthly Revenue at Risk",
        f"{currency} {revenue_at_risk:,.0f}",
        f"{revenue_share:.1%} of stayed customers' revenue",
        is_warning=True,
    )
    show_kpi(grid, "Newly Joined Customers", f"{newly_joined:,}", "Not scored yet")


def show_risk_levels():
    st.subheader("Customers by Risk Level")
    chart = risk_level_chart(summarise_risk_levels(scored), RISK_LEVELS, currency)
    st.echarts_chart(chart, height=340, key="risk_levels")


def show_risk_scores(scores):
    st.subheader("Customer Loss Rate by Risk Score")
    scores = scores.assign(risk_level=scores["churn_rate"].apply(get_risk_level))
    st.echarts_chart(risk_score_chart(scores), height=340, key="risk_scores")


def show_conditions():
    st.subheader("5 Risk Factors")
    conditions = compare_conditions(past)
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**With Condition**")
        chart = condition_chart(conditions["condition"], conditions["rate_with"])
        st.echarts_chart(chart, height=320, key="with_condition")
    with right:
        st.markdown("**Without Condition**")
        chart = condition_chart(conditions["opposite"], conditions["rate_without"])
        st.echarts_chart(chart, height=320, key="without_condition")


def show_score_table(scores):
    column_labels = {
        "risk_score": "Risk Score",
        "past_customers": "Past Customers",
        "past_churned": "Past Lost Customers",
        "churn_rate": st.column_config.NumberColumn("Customer Loss Rate", format="percent"),
        "current_customers": "Stayed Customers",
        "monthly_revenue": st.column_config.NumberColumn(f"Monthly Revenue ({currency})", format="%.0f"),
    }
    st.dataframe(scores, hide_index=True, column_config=column_labels)


show_header("Customer Loss Risk Score")
show_kpis()

scores = summarise_scores(past, scored)
left, right = st.columns(2, gap="large")
with left:
    show_risk_levels()
with right:
    show_risk_scores(scores)

show_conditions()

with st.expander("More Details"):
    show_score_table(scores)

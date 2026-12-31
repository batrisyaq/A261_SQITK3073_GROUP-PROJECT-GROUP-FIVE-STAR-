import streamlit as st

from src.modeling import CALL_COST_USD, build_call_list
from src.ui_utils import show_header, show_kpi

DEFAULT_BUDGET_USD = 20

ctx = st.session_state["ctx"]
currency = ctx["currency"]
fx_rate = ctx["fx_rate"]


def pick_customer_budget():
    budget = st.number_input(
        f"Customer Budget per Person ({currency})",
        min_value=0.0,
        value=round(DEFAULT_BUDGET_USD * fx_rate, 2),
        step=5.0,
        key=f"budget_{currency}_{fx_rate}",
        width=320,
    )
    call_cost = CALL_COST_USD * fx_rate
    st.caption(f"Plus a fixed call cost of USD {CALL_COST_USD} per customer ({currency} {call_cost:.2f})")
    return budget, call_cost


def show_kpis(call_list, budget, call_cost):
    customers = len(call_list)
    very_high = (call_list["risk_level"] == "Very High").sum()
    high = (call_list["risk_level"] == "High").sum()
    budget_total = customers * budget
    call_total = customers * call_cost
    bills = call_list["monthly_bill"]
    revenue_share = bills.sum() / ctx["scored"]["monthly_bill"].sum()

    grid = st.grid(3)
    show_kpi(
        grid,
        "Customers to Contact",
        f"{customers:,}",
        f"Very High risk: {very_high:,}\nHigh risk: {high:,}",
    )
    show_kpi(
        grid,
        "Total Outreach Cost",
        f"{currency} {budget_total + call_total:,.0f}",
        f"Customer budget: {currency} {budget_total:,.0f}\nCall cost: {currency} {call_total:,.0f}",
    )
    show_kpi(
        grid,
        "Monthly Revenue at Risk",
        f"{currency} {bills.sum():,.0f}",
        f"{revenue_share:.1%} of stayed customers' revenue",
    )


def show_call_list(call_list):
    st.subheader("Retention Call List")
    actions = call_list["recommended_action"].value_counts().index.tolist()
    action = st.selectbox("Filter by Recommended Action", ["All"] + actions)
    if action != "All":
        call_list = call_list[call_list["recommended_action"] == action]

    column_names = {
        "rank": "Rank",
        "customer_id": "Customer ID",
        "risk_score": "Risk Score",
        "risk_level": "Risk Level",
        "churn_risk": "Customer Loss Risk (%)",
        "monthly_bill": f"Monthly Bill ({currency})",
        "contract": "Contract",
        "tenure_months": "Stay (m)",
        "recommended_action": "Recommended Action",
    }
    table = call_list[list(column_names)].copy()
    table["churn_risk"] = (table["churn_risk"] * 100).round(1)
    table["monthly_bill"] = table["monthly_bill"].round(2)
    table = table.rename(columns=column_names)

    st.caption(f"Showing {len(table):,} customers")
    st.dataframe(
        table.drop(columns=["Customer Loss Risk (%)"]),
        hide_index=True,
        column_config={
            f"Monthly Bill ({currency})": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    st.download_button(
        "Download Call List (CSV)",
        data=table.to_csv(index=False).encode("utf-8-sig"),
        file_name="telco_retention_call_list.csv",
        type="primary",
        icon=":material/download:",
    )


show_header("Retention Priority")

call_list = build_call_list(ctx["scored"])
if call_list.empty:
    st.info("No high-risk customers found in the loaded dataset.")
    st.stop()

budget, call_cost = pick_customer_budget()
show_kpis(call_list, budget, call_cost)
show_call_list(call_list)

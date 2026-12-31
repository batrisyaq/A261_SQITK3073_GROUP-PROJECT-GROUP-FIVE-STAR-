import streamlit as st

from src.analytics import (
    compare_new_contracts,
    compare_new_reasons,
    reasons_by_group,
    satisfaction_by_reason,
    satisfaction_distribution,
    summarise_cities,
    summarise_groups,
    summarise_reasons,
)
from src.charts import (
    average_score_chart,
    new_customer_chart,
    reason_chart,
    reasons_heatmap,
    satisfaction_comparison_chart,
    satisfaction_count_chart,
    score_breakdown_chart,
)
from src.modeling import NO_CONTRACT
from src.ui_utils import show_header, show_kpi

ctx = st.session_state["ctx"]
customers = ctx["customers"]
currency = ctx["currency"]

churned = customers[customers["customer_status"] == "Churned"]
stayed = customers[customers["customer_status"] == "Stayed"]
has_satisfaction = customers["satisfaction_score"].notna().any()


def show_kpis(top_city):
    risky_group = customers[
        (customers["contract"] == NO_CONTRACT)
        & (customers["internet_type"] == "Fibre Optic")
        & (customers["tenure_months"] <= 12)
    ]

    grid = st.grid(3)
    show_kpi(
        grid,
        "Highest Loss City",
        top_city["city"],
        f"{top_city['churn_rate']:.1%} loss rate\n{top_city['churned']:,} of {top_city['customers']:,} city customers left",
        is_warning=True,
    )
    show_kpi(
        grid,
        "≤12 Months + No Contract + Fibre Optic",
        f"{risky_group['churn_value'].mean():.1%}",
        f"loss rate\n{risky_group['churn_value'].sum():,} of {len(risky_group):,} customers in this group left",
        is_warning=True,
    )
    if has_satisfaction:
        show_kpi(
            grid,
            "Avg Satisfaction (Lost Customers)",
            f"{churned['satisfaction_score'].mean():.2f} / 5",
            f"vs {stayed['satisfaction_score'].mean():.2f} / 5 stayed customers",
        )
    else:
        show_kpi(grid, "Avg Stay Before Leaving", f"{churned['tenure_months'].mean():.1f} months")


def show_main_categories(categories):
    st.subheader("Main Reason Categories")
    chart = reason_chart(categories, "churn_category", currency, label_width=100)
    st.echarts_chart(chart, height=340, key="main_categories")


def show_top_reasons(categories, reasons):
    st.subheader("Top 5 Specific Reasons")
    category = st.selectbox("Filter Category", ["All"] + categories["churn_category"].tolist())
    if category != "All":
        in_category = churned[churned["churn_category"] == category]
        reasons = summarise_reasons(in_category, "churn_reason", len(churned))
    chart = reason_chart(reasons.head(5), "churn_reason", currency, label_width=190)
    st.echarts_chart(chart, height=260, key="top_reasons")
    return category


def show_loss_by_city(cities):
    st.subheader("Loss by City")
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        column_labels = {
            "city": "City",
            "loss_rate": st.column_config.NumberColumn("Loss Rate", format="%.1f%%"),
            "churned": "Lost Customers",
            "main_reason": "Main Reason",
        }
        table = cities.assign(loss_rate=cities["churn_rate"] * 100)
        st.dataframe(table[list(column_labels)], hide_index=True, column_config=column_labels, height=318)
    with right:
        city = st.selectbox("Top 5 Reasons in City", cities["city"].tolist())
        in_city = churned[churned["city"] == city]
        reasons = summarise_reasons(in_city, "churn_reason", len(in_city))
        chart = reason_chart(reasons.head(5), "churn_reason", currency, label_width=150, show_counts=True)
        st.echarts_chart(chart, height=260, key="city_reasons")


def show_satisfaction_scores():
    st.markdown("**Satisfaction Score Distribution (1–5)**")
    views = ["Lost Customers Only (Count)", "Lost vs Stayed (%)"]
    view = st.segmented_control("View", views, default=views[0], required=True)
    distribution = satisfaction_distribution(customers)
    if view == views[0]:
        chart = satisfaction_count_chart(distribution)
    else:
        chart = satisfaction_comparison_chart(distribution)
    st.echarts_chart(chart, height=330, key=f"satisfaction_scores_{view}")


def show_satisfaction_by_reason(category):
    if category == "All":
        st.markdown("**Satisfaction by Reason Category**")
    else:
        st.markdown(f"**Satisfaction by Specific Reason: {category}**")
    views = ["Score Breakdown (%)", "Avg Score"]
    view = st.segmented_control("Display", views, default=views[0], required=True)
    reasons = satisfaction_by_reason(churned, category)
    if view == views[0]:
        chart = score_breakdown_chart(reasons, currency)
    else:
        chart = average_score_chart(reasons, currency)
    st.echarts_chart(chart, height=max(330, len(reasons) * 44 + 85), key=f"satisfaction_reasons_{view}")


def show_new_customers():
    st.subheader("Why New Customers Leave")
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown("**Top 5 Reasons (% of Lost Customers)**")
        chart = new_customer_chart(compare_new_reasons(churned))
        st.echarts_chart(chart, height=340, key="new_customer_reasons")
    with right:
        st.markdown("**Loss Rate by Contract**")
        chart = new_customer_chart(compare_new_contracts(customers, NO_CONTRACT))
        st.echarts_chart(chart, height=340, key="new_customer_contracts")


def show_reasons_by_group():
    group_columns = {
        "Contract": "contract",
        "Internet Type": "internet_type",
        "Length of Stay": "tenure_band",
        "Payment Method": "payment_method",
    }
    metrics = ["Lost Customers Count", "% of Group's Lost Customers"]
    left, right = st.columns([1.3, 1])
    group = left.segmented_control(
        "Compare Across Customer Group", list(group_columns), default="Contract", required=True
    )
    metric = right.segmented_control("Heatmap Metric", metrics, default=metrics[0], required=True)
    column = group_columns[group]

    left, right = st.columns([1.25, 1], gap="large")
    with left:
        chart = reasons_heatmap(reasons_by_group(customers, column), show_percentage=metric == metrics[1])
        st.echarts_chart(chart, height=370, key=f"heatmap_{column}_{metric}")
    with right:
        st.markdown(f"**Overall Customer Loss Rate by {group}**")
        show_group_table(summarise_groups(customers, column), column, group)


def show_group_table(groups, column, label):
    column_labels = {
        column: label,
        "customers": "Total Customers",
        "churned": "Lost Customers",
        "churn_rate": st.column_config.NumberColumn("Customer Loss Rate", format="percent"),
        "lost_revenue": st.column_config.NumberColumn(f"Monthly Revenue Lost ({currency})", format="%.0f"),
        "avg_bill": st.column_config.NumberColumn(f"Avg Bill ({currency})", format="%.2f"),
        "avg_tenure": st.column_config.NumberColumn("Avg Stay (m)", format="%.1f"),
    }
    st.dataframe(groups[list(column_labels)], hide_index=True, column_config=column_labels)


show_header("Reasons for Customer Loss")

if churned.empty:
    st.warning("No lost customers found in the loaded dataset.")
    st.stop()

categories = summarise_reasons(churned, "churn_category", len(churned))
reasons = summarise_reasons(churned, "churn_reason", len(churned))
cities = summarise_cities(customers, churned)
show_kpis(cities.iloc[0])

left, right = st.columns([1, 1.35], gap="large")
with left:
    show_main_categories(categories)
with right:
    selected_category = show_top_reasons(categories, reasons)

show_loss_by_city(cities)

if has_satisfaction:
    st.subheader("Customer Satisfaction Breakdown")
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        show_satisfaction_scores()
    with right:
        show_satisfaction_by_reason(selected_category)

show_new_customers()

with st.expander("More Details"):
    group_tab, city_tab = st.tabs(["Reasons by Customer Group", "Cities by Monthly Revenue Lost"])
    with group_tab:
        show_reasons_by_group()
    with city_tab:
        all_cities = summarise_groups(customers, "city").sort_values("lost_revenue", ascending=False)
        show_group_table(all_cities, "city", "City")

import pandas as pd

SCORES = [1, 2, 3, 4, 5]
FIRST_YEAR_MONTHS = 12
MIN_CITY_CUSTOMERS = 30


def overview_kpis(customers):
    churned = (customers["customer_status"] == "Churned").sum()
    lost_revenue = customers["lost_bill"].sum()
    return {
        "customers": len(customers),
        "churned": churned,
        "churn_rate": churned / len(customers),
        "lost_revenue": lost_revenue,
        "lost_revenue_share": lost_revenue / customers["monthly_bill"].sum(),
    }


def summarise_groups(customers, column):
    groups = customers.groupby(column, as_index=False, observed=True).agg(
        customers=("customer_id", "count"),
        churned=("churn_value", "sum"),
        churn_rate=("churn_value", "mean"),
        lost_revenue=("lost_bill", "sum"),
        avg_bill=("monthly_bill", "mean"),
        avg_tenure=("tenure_months", "mean"),
    )
    if column == "tenure_band":
        return groups
    return groups.sort_values(["churn_rate", "customers"], ascending=False).reset_index(drop=True)


def customer_group_share(customers, contract, internet_type):
    group = customers
    if contract != "All":
        group = group[group["contract"] == contract]
    if internet_type != "All":
        group = group[group["internet_type"] == internet_type]
    return {
        "% of Customers": len(group) / len(customers),
        "% of Churned": group["churn_value"].sum() / max(customers["churn_value"].sum(), 1),
        "% of Revenue Lost": group["lost_bill"].sum() / max(customers["lost_bill"].sum(), 1),
    }


def summarise_reasons(churned, column, total_churned):
    reasons = churned.groupby(column, as_index=False).agg(
        churned=("customer_id", "count"),
        lost_revenue=("lost_bill", "sum"),
        avg_tenure=("tenure_months", "mean"),
    )
    reasons["share"] = reasons["churned"] / total_churned
    return reasons.sort_values("churned", ascending=False).reset_index(drop=True)


def reasons_by_group(customers, column):
    groups = summarise_groups(customers, column).set_index(column)
    churned = customers[customers["customer_status"] == "Churned"]

    counts = pd.crosstab(churned["churn_category"], churned[column])
    counts = counts.reindex(columns=groups.index, fill_value=0)
    counts = counts.loc[counts.sum(axis=1).sort_values(ascending=False).index]
    return {
        "counts": counts,
        "pct_of_churned": counts / counts.sum().clip(lower=1) * 100,
        "pct_of_customers": counts / groups["customers"] * 100,
    }


def satisfaction_distribution(customers):
    distribution = pd.DataFrame({"score": SCORES})
    for status in ["Churned", "Stayed"]:
        scores = customers.loc[customers["customer_status"] == status, "satisfaction_score"]
        counts = scores.value_counts().reindex(SCORES, fill_value=0)
        distribution[f"{status.lower()}_count"] = counts.to_numpy()
        distribution[f"{status.lower()}_pct"] = (counts / max(counts.sum(), 1) * 100).to_numpy()
    return distribution


def satisfaction_by_reason(churned, category):
    column = "churn_category"
    if category != "All":
        churned = churned[churned["churn_category"] == category]
        column = "churn_reason"

    summary = churned.groupby(column).agg(
        churned=("customer_id", "count"),
        avg_score=("satisfaction_score", "mean"),
        lost_revenue=("lost_bill", "sum"),
    )
    score_counts = pd.crosstab(churned[column], churned["satisfaction_score"])
    score_counts = score_counts.reindex(columns=SCORES, fill_value=0)
    summary = summary.join(score_counts)
    return summary.sort_values(["avg_score", "churned"], ascending=[True, False])


def summarise_cities(customers, churned):
    cities = summarise_groups(customers, "city")
    cities = cities[(cities["customers"] >= MIN_CITY_CUSTOMERS) & (cities["churned"] > 0)]
    main_reasons = churned.groupby("city")["churn_reason"].agg(lambda reasons: " / ".join(reasons.mode()))
    return cities.assign(main_reason=cities["city"].map(main_reasons))


def compare_new_reasons(churned):
    is_new = churned["tenure_months"] <= FIRST_YEAR_MONTHS
    new = churned[is_new]["churn_reason"].value_counts(normalize=True) * 100
    existing = churned[~is_new]["churn_reason"].value_counts(normalize=True) * 100
    top_reasons = new.head(5)
    return pd.DataFrame({"new": top_reasons, "existing": existing.reindex(top_reasons.index, fill_value=0)})


def compare_new_contracts(customers, no_contract):
    is_new = customers["tenure_months"] <= FIRST_YEAR_MONTHS
    without_contract = customers["contract"] == no_contract
    rows = {}
    for label, group in [("No Contract", without_contract), ("Has Contract", ~without_contract)]:
        rows[label] = {
            "new": customers[group & is_new]["churn_value"].mean() * 100,
            "existing": customers[group & ~is_new]["churn_value"].mean() * 100,
        }
    return pd.DataFrame(rows).T

import pandas as pd

NO_CONTRACT = "No Contract Monthly Plan"
NO_INTERNET = "Without Internet Service"

RISK_LEVELS = {
    "Low": "Low (<20%)",
    "Moderate": "Moderate (20–39%)",
    "High": "High (40–59%)",
    "Very High": "Very High (60%+)",
}
HIGH_RISK_LEVELS = ["High", "Very High"]

OPPOSITE_CONDITIONS = {
    "No Contract": "Has Contract",
    "Stay of 12 Months or Less": "Stay over 12 Months",
    "Fibre Optic": "Not Fibre Optic",
    "No Online Security": "Has Online Security",
    "No Tech Support": "Has Tech Support",
}

NEW_CUSTOMER_MONTHS = 3
CALL_COST_USD = 2


def check_conditions(customers):
    has_internet = customers["internet_type"] != NO_INTERNET
    return pd.DataFrame(
        {
            "No Contract": customers["contract"] == NO_CONTRACT,
            "Stay of 12 Months or Less": customers["tenure_months"] <= 12,
            "Fibre Optic": customers["internet_type"] == "Fibre Optic",
            "No Online Security": has_internet & (customers["online_security"] == "No"),
            "No Tech Support": has_internet & (customers["premium_tech_support"] == "No"),
        }
    )


def get_past_customers(customers):
    is_known = customers["customer_status"].isin(["Stayed", "Churned"])
    return customers[is_known & (customers["tenure_months"] > NEW_CUSTOMER_MONTHS)]


def get_risk_level(risk):
    if risk >= 0.60:
        return "Very High"
    if risk >= 0.40:
        return "High"
    if risk >= 0.20:
        return "Moderate"
    return "Low"


def score_customers(customers):
    customers = customers.assign(risk_score=check_conditions(customers).sum(axis=1))
    past = get_past_customers(customers)
    churn_rates = past.groupby("risk_score")["churn_value"].mean()

    scored = customers[customers["customer_status"] == "Stayed"].copy()
    scored["churn_risk"] = scored["risk_score"].map(churn_rates)
    scored["risk_level"] = scored["churn_risk"].apply(get_risk_level)
    return scored, past


def summarise_risk_levels(scored):
    summary = scored.groupby("risk_level").agg(
        customers=("customer_id", "count"),
        monthly_revenue=("monthly_bill", "sum"),
    )
    summary = summary.reindex(list(RISK_LEVELS), fill_value=0)
    summary["share"] = summary["customers"] / summary["customers"].sum()
    return summary


def summarise_scores(past, scored):
    scores = past.groupby("risk_score").agg(
        past_customers=("customer_id", "count"),
        past_churned=("churn_value", "sum"),
        churn_rate=("churn_value", "mean"),
    )
    current = scored.groupby("risk_score").agg(
        current_customers=("customer_id", "count"),
        monthly_revenue=("monthly_bill", "sum"),
    )
    return scores.join(current).fillna(0).reset_index()


def compare_conditions(past):
    conditions = check_conditions(past)
    has_internet = past["internet_type"] != NO_INTERNET

    rows = []
    for name in conditions.columns:
        has_condition = conditions[name]
        no_condition = ~has_condition
        if name in ["No Online Security", "No Tech Support"]:
            no_condition = no_condition & has_internet
        rows.append(
            {
                "condition": name,
                "opposite": OPPOSITE_CONDITIONS[name],
                "rate_with": past.loc[has_condition, "churn_value"].mean() * 100,
                "rate_without": past.loc[no_condition, "churn_value"].mean() * 100,
            }
        )
    return pd.DataFrame(rows).sort_values("rate_with", ascending=False)


def recommend_action(customer):
    has_internet = customer["internet_type"] != NO_INTERNET
    offers = []
    if customer["contract"] == NO_CONTRACT:
        offers.append("1-Year Contract")
    if has_internet and customer["premium_tech_support"] == "No":
        offers.append("Tech Support")
    elif has_internet and customer["online_security"] == "No":
        offers.append("Online Security")
    return " + ".join(offers) if offers else "Loyalty Call"


def build_call_list(scored):
    call_list = scored[scored["risk_level"].isin(HIGH_RISK_LEVELS)]
    call_list = call_list.sort_values(["risk_score", "monthly_bill"], ascending=False)
    call_list["rank"] = range(1, len(call_list) + 1)
    call_list["recommended_action"] = [recommend_action(customer) for _, customer in call_list.iterrows()]
    return call_list

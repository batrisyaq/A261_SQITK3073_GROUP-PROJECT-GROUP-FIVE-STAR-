BLUE = "#2563eb"
RED = "#dc2626"
GREEN = "#16a34a"
AMBER = "#d97706"
ORANGE = "#f97316"

STATUS_COLOURS = {"Stayed": GREEN, "Churned": RED, "Newly Joined": AMBER}
RISK_COLOURS = {"Low": GREEN, "Moderate": AMBER, "High": ORANGE, "Very High": RED}
SCORE_COLOURS = {1: RED, 2: ORANGE, 3: "#f59e0b", 4: "#65a30d", 5: GREEN}

DASHED_LINES = {"lineStyle": {"type": "dashed", "color": "#e2e8f0"}}


def chart_area(left=8, right=24, top=12, bottom=26):
    return {
        "left": left,
        "right": right,
        "top": top,
        "bottom": bottom,
        "outerBoundsMode": "same",
        "outerBoundsContain": "axisLabel",
    }


def make_bar(name, value, text, colour, details=()):
    return {"name": name, "value": [value, name, text, *details], "itemStyle": {"color": colour}}


def bar_chart(
    bars, horizontal=True, axis_name="", axis_format="{value}", label_width=200, bar_width=28, right=64
):
    detail_count = len(bars[0]["value"]) - 3
    tooltip_lines = ["<b>{@[1]}</b>"] + [f"{{@[{position}]}}" for position in range(3, 3 + detail_count)]

    name_axis = {
        "type": "category",
        "data": [bar["name"] for bar in bars],
        "inverse": horizontal,
        "axisTick": {"show": False},
        "axisLabel": {"interval": 0, "width": label_width, "overflow": "break", "lineHeight": 14},
    }
    value_axis = {
        "type": "value",
        "name": axis_name,
        "axisLabel": {"formatter": axis_format},
        "splitLine": DASHED_LINES,
    }
    return {
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "formatter": "<br/>".join(tooltip_lines),
        },
        "grid": chart_area(right=right) if horizontal else chart_area(left=14, right=18, top=30, bottom=34),
        "xAxis": value_axis if horizontal else name_axis,
        "yAxis": name_axis if horizontal else value_axis,
        "series": [
            {
                "type": "bar",
                "barMaxWidth": bar_width,
                "dimensions": [{"name": "value", "type": "number"}, "name", "text"]
                + [f"detail_{number}" for number in range(detail_count)],
                "encode": {"x": 0, "y": 1} if horizontal else {"x": 1, "y": 0},
                "itemStyle": {"borderRadius": [0, 4, 4, 0] if horizontal else [5, 5, 0, 0]},
                "label": {"show": True, "position": "right" if horizontal else "top", "formatter": "{@[2]}"},
                "data": bars,
            }
        ],
    }


def status_donut_chart(status_counts):
    slices = [
        {
            "name": "Lost" if status == "Churned" else status,
            "value": int(count),
            "itemStyle": {"color": STATUS_COLOURS[status]},
        }
        for status, count in status_counts.items()
    ]
    return {
        "tooltip": {"trigger": "item", "formatter": "{b}: {c} customers ({d}%)"},
        "legend": {"bottom": 0},
        "series": [
            {
                "type": "pie",
                "percentPrecision": 1,
                "radius": ["42%", "64%"],
                "center": ["50%", "44%"],
                "itemStyle": {"borderRadius": 6, "borderColor": "#fff", "borderWidth": 2},
                "label": {"formatter": "{b}\n{d}%", "overflow": "none"},
                "data": slices,
            }
        ],
    }


def customer_flow_chart(joined_count, lost_count):
    bars = []
    for name, count, colour in [
        ("Joined Customers (Inflow)", joined_count, GREEN),
        ("Lost Customers (Outflow)", lost_count, RED),
    ]:
        bars.append(make_bar(name, int(count), f"{count:,}", colour, [f"Customers: {count:,}"]))
    return bar_chart(bars, label_width=180, bar_width=34)


def length_of_stay_chart(groups):
    rounded_top = [4, 4, 0, 0]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "cross"}},
        "legend": {"bottom": 0},
        "grid": chart_area(left=14, right=14, top=28, bottom=46),
        "xAxis": {"type": "category", "data": groups["tenure_band"].tolist()},
        "yAxis": [
            {"type": "value", "name": "Customers"},
            {"type": "value", "name": "Loss %", "axisLabel": {"formatter": "{value}%"}},
        ],
        "series": [
            {
                "name": "Total Customers",
                "type": "bar",
                "data": groups["customers"].tolist(),
                "itemStyle": {"color": "#93c5fd", "borderRadius": rounded_top},
            },
            {
                "name": "Lost Customers",
                "type": "bar",
                "data": groups["churned"].tolist(),
                "itemStyle": {"color": RED, "borderRadius": rounded_top},
            },
            {
                "name": "Customer Loss Rate (%)",
                "type": "line",
                "yAxisIndex": 1,
                "smooth": True,
                "data": (groups["churn_rate"] * 100).round(1).tolist(),
                "itemStyle": {"color": BLUE},
                "lineStyle": {"width": 3},
                "tooltip": {"valueFormatter": "%.1f%%"},
            },
        ],
    }


def churn_rate_chart(groups, column):
    bars = []
    for _, group in groups.iterrows():
        rate = group["churn_rate"] * 100
        details = [
            f"Customer Loss Rate: {rate:.1f}%",
            f"Lost Customers: {group['churned']:,}",
            f"Total Customers: {group['customers']:,}",
        ]
        bars.append(make_bar(group[column], round(rate, 1), f"{rate:.1f}%", RED, details))
    return bar_chart(bars, axis_format="{value}%", label_width=175)


def group_share_chart(shares):
    bars = []
    for label, share in shares.items():
        colour = BLUE if label == "% of Customers" else RED
        display_label = "% of Lost Customers" if label == "% of Churned" else label
        bars.append(make_bar(display_label, round(share * 100, 1), f"{share:.1%}", colour, [f"Share: {share:.1%}"]))
    chart = bar_chart(bars, axis_format="{value}%", label_width=110, bar_width=44, right=24)
    chart["xAxis"]["max"] = 100
    return chart


def reason_chart(reasons, column, currency, label_width, show_counts=False):
    bars = []
    for _, reason in reasons.iterrows():
        share_label = "% of City's Lost Customers" if show_counts else "% of Lost Customers"
        details = [
            f"{share_label}: {reason['share']:.1%}",
            f"Lost Customers: {reason['churned']:,} customers",
            f"Monthly Revenue Lost: {currency} {reason['lost_revenue']:,.0f}",
            f"Avg Stay: {reason['avg_tenure']:.1f} months",
        ]
        text = f"{int(reason['churned']):,} ({reason['share']:.1%})" if show_counts else f"{reason['share']:.1%}"
        bars.append(
            make_bar(reason[column], round(reason["share"] * 100, 1), text, RED, details)
        )
    return bar_chart(bars, axis_format="{value}%", label_width=label_width, right=100 if show_counts else 64)


def reasons_heatmap(matrix, show_percentage):
    counts = matrix["counts"]
    cells = []
    for row, reason in enumerate(counts.index):
        for column, group in enumerate(counts.columns):
            count = int(counts.iloc[row, column])
            pct_of_churned = matrix["pct_of_churned"].iloc[row, column]
            pct_of_customers = matrix["pct_of_customers"].iloc[row, column]
            cells.append(
                [
                    column,
                    row,
                    round(pct_of_churned, 1) if show_percentage else count,
                    f"{reason} · {group}",
                    f"Lost Customers: {count:,} customers",
                    f"% of Group's Lost Customers: {pct_of_churned:.1f}%",
                    f"% of Group's Total: {pct_of_customers:.1f}%",
                ]
            )
    highest = max(cell[2] for cell in cells)
    unit = "%" if show_percentage else ""
    return {
        "tooltip": {
            "trigger": "item",
            "position": "top",
            "formatter": "<b>{@[3]}</b><br/>{@[4]}<br/>{@[5]}<br/>{@[6]}",
        },
        "grid": chart_area(left=12, right=18, top=16, bottom=84),
        "xAxis": {
            "type": "category",
            "data": counts.columns.tolist(),
            "axisLabel": {"interval": 0, "rotate": 14, "width": 135, "overflow": "break", "lineHeight": 13},
        },
        "yAxis": {"type": "category", "data": counts.index.tolist(), "inverse": True},
        "visualMap": {
            "min": 0,
            "max": highest,
            "dimension": 2,
            "orient": "horizontal",
            "left": "center",
            "bottom": 2,
            "text": [f"High ({highest:,}{unit})", "Low (0)"],
            "inRange": {"color": ["#f1f5f9", "#93c5fd", "#1d4ed8"]},
        },
        "series": [
            {"type": "heatmap", "data": cells, "label": {"show": True, "formatter": f"{{@[2]}}{unit}"}}
        ],
    }


def satisfaction_count_chart(distribution):
    bars = []
    for _, row in distribution.iterrows():
        score = int(row["score"])
        count = int(row["churned_count"])
        details = [f"Lost Customers: {count:,} customers", f"% of Lost Customers: {row['churned_pct']:.1f}%"]
        bars.append(make_bar(f"{score} / 5", count, f"{count:,}", SCORE_COLOURS[score], details))
    return bar_chart(bars, horizontal=False, axis_name="Lost Customers", label_width=60, bar_width=52)


def satisfaction_comparison_chart(distribution):
    series = [
        {
            "name": f"{'Lost Customers' if status == 'Churned' else status} (%)",
            "type": "bar",
            "barMaxWidth": 34,
            "data": distribution[f"{status.lower()}_pct"].round(1).tolist(),
            "itemStyle": {"color": STATUS_COLOURS[status], "borderRadius": [4, 4, 0, 0]},
        }
        for status in ["Churned", "Stayed"]
    ]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "%.1f%%"},
        "legend": {"bottom": 0},
        "grid": chart_area(left=14, right=18, top=28, bottom=48),
        "xAxis": {
            "type": "category",
            "data": [f"{score} / 5" for score in distribution["score"]],
            "axisTick": {"show": False},
        },
        "yAxis": {
            "type": "value",
            "name": "% of Group",
            "axisLabel": {"formatter": "{value}%"},
            "splitLine": DASHED_LINES,
        },
        "series": series,
    }


def score_breakdown_chart(reasons, currency):
    series = []
    for score, colour in SCORE_COLOURS.items():
        parts = []
        for name, reason in reasons.iterrows():
            count = int(reason[score])
            share = count / reason["churned"]
            parts.append(
                {
                    "value": [
                        round(share * 100, 2),
                        name,
                        f"Share: {share:.1%} ({count:,} customers)",
                        f"Group Avg Score: {reason['avg_score']:.2f} / 5",
                        f"Total Lost Customers: {int(reason['churned']):,}",
                        f"Monthly Revenue Lost: {currency} {reason['lost_revenue']:,.0f}",
                    ],
                    "label": {
                        "show": share >= 0.1,
                        "formatter": f"{share:.0%}",
                        "color": "#ffffff",
                        "fontSize": 11,
                    },
                }
            )
        series.append(
            {
                "name": f"Score {score}",
                "type": "bar",
                "stack": "scores",
                "barMaxWidth": 28,
                "itemStyle": {"color": colour},
                "dimensions": [
                    {"name": "share", "type": "number"},
                    "name",
                    "share_text",
                    "avg",
                    "total",
                    "revenue",
                ],
                "encode": {"x": 0, "y": 1},
                "data": parts,
            }
        )
    return {
        "tooltip": {
            "trigger": "item",
            "formatter": "<b>{a} · {@[1]}</b><br/>{@[2]}<br/>{@[3]}<br/>{@[4]}<br/>{@[5]}",
        },
        "legend": {"bottom": 0},
        "grid": chart_area(left=10, right=20, top=14, bottom=52),
        "xAxis": {
            "type": "value",
            "max": 100,
            "axisLabel": {"formatter": "{value}%"},
            "splitLine": DASHED_LINES,
        },
        "yAxis": {
            "type": "category",
            "data": reasons.index.tolist(),
            "inverse": True,
            "axisTick": {"show": False},
            "axisLabel": {"width": 175, "overflow": "break", "interval": 0, "fontSize": 11},
        },
        "series": series,
    }


def average_score_chart(reasons, currency):
    bars = []
    for name, reason in reasons.iterrows():
        average = reason["avg_score"]
        if average <= 1.5:
            colour = SCORE_COLOURS[1]
        elif average <= 2:
            colour = SCORE_COLOURS[2]
        else:
            colour = SCORE_COLOURS[3]
        details = [
            f"Avg Satisfaction: {average:.2f} / 5",
            f"Lost Customers: {int(reason['churned']):,} customers",
            f"Monthly Revenue Lost: {currency} {reason['lost_revenue']:,.0f}",
        ]
        bars.append(make_bar(name, round(average, 2), f"{average:.2f} / 5", colour, details))
    chart = bar_chart(bars, axis_format="{value} / 5", label_width=175, bar_width=26)
    chart["xAxis"].update({"max": 5, "interval": 1})
    return chart


def risk_level_chart(risk_levels, labels, currency):
    bars = []
    for level, row in risk_levels.iterrows():
        customers = int(row["customers"])
        details = [
            f"Customers: {customers:,}",
            f"% of Customers: {row['share']:.1%}",
            f"Monthly Revenue: {currency} {row['monthly_revenue']:,.0f}",
        ]
        bars.append(make_bar(labels[level], customers, f"{customers:,}", RISK_COLOURS[level], details))
    return bar_chart(bars, horizontal=False, axis_name="Customers", label_width=75, bar_width=56)


def risk_score_chart(scores):
    bars = []
    for _, row in scores.iterrows():
        level = row["risk_level"]
        rate = row["churn_rate"] * 100
        details = [
            f"Customer Loss Rate: {rate:.1f}%",
            f"Lost Customers: {int(row['past_churned']):,} of {int(row['past_customers']):,} past customers",
            f"Risk Level: {level}",
        ]
        name = f"Score {int(row['risk_score'])}"
        bars.append(make_bar(name, round(rate, 1), f"{rate:.1f}%", RISK_COLOURS[level], details))
    return bar_chart(
        bars, horizontal=False, axis_name="Loss Rate", axis_format="{value}%", label_width=60, bar_width=48
    )


def condition_chart(names, churn_rates):
    churned = churn_rates.round(1)
    series = [
        {
            "name": "Lost Customers" if status == "Churned" else status,
            "type": "bar",
            "stack": "customers",
            "barMaxWidth": 30,
            "itemStyle": {"color": STATUS_COLOURS[status]},
            "label": {"show": True, "position": position, "color": "#ffffff", "fontSize": 11},
            "data": [{"value": rate, "label": {"formatter": f"{rate:.1f}%"}} for rate in rates],
        }
        for status, rates, position in [
            ("Churned", churned.tolist(), "insideLeft"),
            ("Stayed", (100 - churned).round(1).tolist(), "inside"),
        ]
    ]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "%.1f%%"},
        "legend": {"bottom": 0},
        "grid": chart_area(right=20, bottom=52),
        "xAxis": {
            "type": "value",
            "max": 100,
            "axisLabel": {"formatter": "{value}%"},
            "splitLine": DASHED_LINES,
        },
        "yAxis": {
            "type": "category",
            "data": names.tolist(),
            "inverse": True,
            "axisTick": {"show": False},
        },
        "series": series,
    }


def new_customer_chart(comparison):
    series = [
        {
            "name": name,
            "type": "bar",
            "barMaxWidth": 20,
            "itemStyle": {"color": colour, "borderRadius": [0, 4, 4, 0]},
            "label": {"show": True, "position": "right", "formatter": "{c}%"},
            "data": comparison[column].round(1).tolist(),
        }
        for name, column, colour in [
            ("≤12 Months", "new", RED),
            (">12 Months", "existing", "#94a3b8"),
        ]
    ]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "%.1f%%"},
        "legend": {"bottom": 0},
        "grid": chart_area(right=56, bottom=52),
        "xAxis": {"type": "value", "axisLabel": {"formatter": "{value}%"}, "splitLine": DASHED_LINES},
        "yAxis": {
            "type": "category",
            "data": comparison.index.tolist(),
            "inverse": True,
            "axisTick": {"show": False},
            "axisLabel": {"interval": 0, "width": 190, "overflow": "break"},
        },
        "series": series,
    }

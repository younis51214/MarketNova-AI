
from services.data_processing import (
    load_dataset,
    generate_dataset_summary
)

from services.dataset_service import (
    get_dataset_path
)

from flask import current_app

import pandas as pd
import numpy as np
import math
import re
import time


# ==========================================
# MARKETNOVA AI - BUSINESS INSIGHTS ENGINE
# Intelligence Beyond Data
# ==========================================

COLUMN_ALIASES = {

    "revenue": [
        "revenue",
        "sales_revenue",
        "total_revenue",
        "sales_amount",
        "total_sales",
        "income"
    ],

    "cost": [
        "cost",
        "total_cost",
        "expenses",
        "total_expenses",
        "expenditure"
    ],

    "ad_spend": [
        "ad_spend",
        "advertising_cost",
        "marketing_spend",
        "marketing_cost",
        "advertising_spend"
    ],

    "customers": [
        "customers",
        "total_customers",
        "customer_count",
        "number_of_customers"
    ],

    "campaign": [
        "campaign",
        "campaign_name",
        "channel",
        "marketing_channel",
        "platform"
    ],

    "profit": [
        "profit",
        "net_profit",
        "total_profit"
    ],

    "clicks": [
        "clicks",
        "total_clicks"
    ],

    "impressions": [
        "impressions",
        "total_impressions"
    ],

    "conversions": [
        "conversions",
        "total_conversions"
    ]

}


# ==========================================
# SAFE NUMERIC VALUES
# ==========================================

def safe_number(value):

    try:

        value = float(value)

        if not math.isfinite(value):

            return None

        return round(value, 4)

    except (ValueError, TypeError, OverflowError):

        return None


# ==========================================
# NORMALIZE COLUMN NAME
# ==========================================

def normalize_name(name):

    name = str(name).strip().lower()

    name = re.sub(
        r"[^\w]+",
        "_",
        name
    )

    return name.strip("_")


# ==========================================
# AUTOMATIC BUSINESS COLUMN DETECTION
# ==========================================

def detect_business_columns(dataframe):

    normalized = {}

    for column in dataframe.columns:

        normalized.setdefault(
            normalize_name(column),
            []
        ).append(column)

    detected = {}

    for metric, aliases in COLUMN_ALIASES.items():

        for alias in aliases:

            matches = normalized.get(alias, [])

            if len(matches) == 1:

                detected[metric] = matches[0]

                break

    return detected


# ==========================================
# CONVERT BUSINESS VALUES TO NUMERIC
# ==========================================

def numeric_series(dataframe, column):

    return pd.to_numeric(

        dataframe[column],

        errors="coerce"

    ).replace(

        [np.inf, -np.inf],

        np.nan

    )


# ==========================================
# GENERATE INSIGHT OBJECT
# ==========================================

def create_insight(
    category,
    title,
    message,
    priority="medium"
):

    return {

        "category": category,

        "title": title,

        "message": message,

        "priority": priority

    }


# ==========================================
# DATA QUALITY INTELLIGENCE
# ==========================================

def analyze_data_quality(summary):

    insights = []

    missing = summary["missing_values"]

    duplicates = summary["duplicate_rows"]

    quality = summary["data_quality_score"]

    if missing > 0:

        insights.append(

            create_insight(

                "Data Quality",

                "Missing Values Detected",

                f"The dataset contains {missing} "
                "missing values. Review incomplete "
                "records before making decisions.",

                "high"

            )

        )

    if duplicates > 0:

        insights.append(

            create_insight(

                "Data Quality",

                "Duplicate Records Detected",

                f"{duplicates} duplicate records "
                "were identified. Verify whether "
                "they represent valid transactions.",

                "high"

            )

        )

    if quality >= 95:

        insights.append(

            create_insight(

                "Data Quality",

                "High Completeness and Uniqueness",

                f"The rule-based quality score is "
                f"{quality}%. Verify accuracy "
                "before relying on the results.",

                "low"

            )

        )

    elif quality < 80:

        insights.append(

            create_insight(

                "Data Quality",

                "Data Quality Requires Attention",

                "Consider reviewing and cleaning "
                "the dataset before analysis.",

                "high"

            )

        )

    return insights


# ==========================================
# REVENUE INTELLIGENCE
# ==========================================

def analyze_revenue(dataframe, columns):

    if "revenue" not in columns:

        return {}, []

    revenue = numeric_series(

        dataframe,

        columns["revenue"]

    ).dropna()

    if revenue.empty:

        return {}, []

    metrics = {

        "total_revenue":
            safe_number(revenue.sum()),

        "average_revenue":
            safe_number(revenue.mean()),

        "maximum_revenue":
            safe_number(revenue.max()),

        "minimum_revenue":
            safe_number(revenue.min()),

        "median_revenue":
            safe_number(revenue.median()),

        "valid_revenue_records":
            int(len(revenue))

    }

    insights = [

        create_insight(

            "Revenue",

            "Revenue Performance",

            f"Recorded revenue totals "
            f"{revenue.sum():,.2f}, with an "
            f"average of {revenue.mean():,.2f} "
            "per usable record.",

            "low"

        )

    ]

    if (revenue < 0).any():

        insights.append(

            create_insight(

                "Risk",

                "Negative Revenue Detected",

                "Review negative revenue values "
                "for refunds, adjustments or errors.",

                "high"

            )

        )

    return metrics, insights


# ==========================================
# PROFITABILITY INTELLIGENCE
# ==========================================

def analyze_profitability(dataframe, columns):

    if not all(

        metric in columns

        for metric in ["revenue", "cost"]

    ):

        return {}, []

    data = pd.DataFrame({

        "revenue": numeric_series(
            dataframe,
            columns["revenue"]
        ),

        "cost": numeric_series(
            dataframe,
            columns["cost"]
        )

    }).dropna()

    if data.empty:

        return {}, []

    revenue = float(data["revenue"].sum())

    cost = float(data["cost"].sum())

    profit = revenue - cost

    margin = (

        profit / revenue * 100

        if revenue > 0

        else None

    )

    roi = (

        profit / cost * 100

        if cost > 0

        else None

    )

    loss_records = int(

        (data["revenue"] < data["cost"]).sum()

    )

    metrics = {

        "matched_records": len(data),

        "excluded_records":
            len(dataframe) - len(data),

        "matched_revenue":
            safe_number(revenue),

        "total_cost":
            safe_number(cost),

        "estimated_profit":
            safe_number(profit),

        "estimated_profit_margin":
            safe_number(margin),

        "return_on_recorded_cost":
            safe_number(roi),

        "loss_making_records":
            loss_records

    }

    insights = []

    if profit > 0:

        insights.append(

            create_insight(

                "Profitability",

                "Positive Recorded Profit",

                f"Revenue exceeds recorded costs "
                f"by {profit:,.2f} across records "
                "with both values available.",

                "low"

            )

        )

    elif profit < 0:

        insights.append(

            create_insight(

                "Risk",

                "Recorded Costs Exceed Revenue",

                "Review expenses, pricing and "
                "campaign efficiency.",

                "high"

            )

        )

    if loss_records > 0:

        insights.append(

            create_insight(

                "Risk",

                "Loss-Making Records",

                f"{loss_records} records have "
                "costs greater than revenue.",

                "high"

            )

        )

    if len(data) < len(dataframe):

        insights.append(

            create_insight(

                "Data Quality",

                "Incomplete Profitability Data",

                f"{len(dataframe) - len(data)} "
                "records were excluded because "
                "revenue or cost was unavailable.",

                "high"

            )

        )

    return metrics, insights


# ==========================================
# CAMPAIGN INTELLIGENCE
# ==========================================

def analyze_campaigns(dataframe, columns):

    if not all(

        metric in columns

        for metric in ["campaign", "revenue"]

    ):

        return {}, []

    data = pd.DataFrame({

        "campaign":
            dataframe[columns["campaign"]],

        "revenue": numeric_series(

            dataframe,

            columns["revenue"]

        )

    }).dropna()

    if data.empty:

        return {}, []

    grouped = data.groupby(

        "campaign",

        observed=True

    )["revenue"].sum().sort_values(

        ascending=False

    )

    best = str(grouped.index[0])

    lowest = str(grouped.index[-1])

    total = float(grouped.sum())

    concentration = (

        float(grouped.iloc[0]) / total * 100

        if total > 0 and (grouped >= 0).all()

        else None

    )

    rankings = [

        {

            "campaign": str(name),

            "revenue": safe_number(value)

        }

        for name, value in grouped.head(20).items()

    ]

    metrics = {

        "campaign_count": len(grouped),

        "highest_revenue_campaign": best,

        "lowest_revenue_campaign": lowest,

        "top_campaign_revenue_share":
            safe_number(concentration),

        "campaign_rankings": rankings

    }

    insights = [

        create_insight(

            "Campaign Intelligence",

            "Highest Revenue Campaign",

            f"{best} generates the highest "
            "recorded revenue. Compare its costs "
            "and conversion performance before "
            "increasing investment.",

            "medium"

        )

    ]

    if len(grouped) > 1:

        insights.append(

            create_insight(

                "Growth Opportunity",

                "Campaign Improvement Opportunity",

                f"Review {lowest} to identify "
                "possible improvements in targeting, "
                "conversion rates and efficiency.",

                "medium"

            )

        )

    if concentration is not None and concentration > 60:

        insights.append(

            create_insight(

                "Risk",

                "Revenue Concentration",

                f"{best} represents "
                f"{concentration:.2f}% of grouped "
                "revenue. Review dependence on "
                "a single marketing channel.",

                "high"

            )

        )

    return metrics, insights


# ==========================================
# MARKETING PERFORMANCE METRICS
# ==========================================

def analyze_marketing_metrics(dataframe, columns):

    metrics = {}

    insights = []

    ratios = [

        (
            "click_through_rate",
            "clicks",
            "impressions",
            100
        ),

        (
            "conversion_rate",
            "conversions",
            "clicks",
            100
        ),

        (
            "cost_per_click",
            "ad_spend",
            "clicks",
            1
        ),

        (
            "cost_per_conversion",
            "ad_spend",
            "conversions",
            1
        ),

        (
            "revenue_to_ad_spend_ratio",
            "revenue",
            "ad_spend",
            1
        )

    ]

    for name, numerator, denominator, multiplier in ratios:

        if numerator not in columns:

            continue

        if denominator not in columns:

            continue

        data = pd.DataFrame({

            "numerator": numeric_series(

                dataframe,

                columns[numerator]

            ),

            "denominator": numeric_series(

                dataframe,

                columns[denominator]

            )

        }).dropna()

        if data.empty:

            continue

        if (data["denominator"] < 0).any():

            continue

        if name in [

            "click_through_rate",

            "conversion_rate"

        ]:

            if (

                (data["numerator"] < 0).any()

                or

                (data["numerator"] >
                 data["denominator"]).any()

            ):

                continue

        total_denominator = data[
            "denominator"
        ].sum()

        if total_denominator <= 0:

            continue

        value = (

            data["numerator"].sum()

            / total_denominator

            * multiplier

        )

        metrics[name] = {

            "value": safe_number(value),

            "matched_records": len(data)

        }

    if metrics:

        insights.append(

            create_insight(

                "Marketing Performance",

                "Marketing Metrics Available",

                f"{len(metrics)} marketing "
                "performance indicators were "
                "calculated from available data.",

                "low"

            )

        )

    return metrics, insights


# ==========================================
# COMPLETE BUSINESS INSIGHTS REPORT
# ==========================================

def generate_business_insights(dataframe):

    started = time.perf_counter()

    summary = generate_dataset_summary(
        dataframe
    )

    columns = detect_business_columns(
        dataframe
    )

    insights = analyze_data_quality(
        summary
    )

    revenue, results = analyze_revenue(

        dataframe,

        columns

    )

    insights.extend(results)

    profitability, results = analyze_profitability(

        dataframe,

        columns

    )

    insights.extend(results)

    campaigns, results = analyze_campaigns(

        dataframe,

        columns

    )

    insights.extend(results)

    marketing, results = analyze_marketing_metrics(

        dataframe,

        columns

    )

    insights.extend(results)

    if not columns:

        insights.append(

            create_insight(

                "Dataset Intelligence",

                "General Dataset Detected",

                "No recognized business metric "
                "columns were found. General "
                "statistical analysis is available.",

                "medium"

            )

        )

    priority_order = {

        "high": 0,

        "medium": 1,

        "low": 2

    }

    insights.sort(

        key=lambda item: priority_order.get(

            item["priority"],

            3

        )

    )

    return {

        "detected_columns": columns,

        "data_quality_score":
            summary["data_quality_score"],

        "revenue_metrics": revenue,

        "profitability_metrics": profitability,

        "campaign_metrics": campaigns,

        "marketing_metrics": marketing,

        "total_insights": len(insights),

        "high_priority_insights": sum(

            item["priority"] == "high"

            for item in insights

        ),

        "insights": insights,

        "analysis_method": "Rule-based intelligence",

        "processing_time": round(

            time.perf_counter() - started,

            4

        )

    }


# ==========================================
# REGISTERED USER BUSINESS INSIGHTS
# ==========================================

def generate_user_insights(user_id, public_id):

    try:

        path = get_dataset_path(

            user_id,

            public_id

        )

        dataframe = load_dataset(path)

        report = generate_business_insights(

            dataframe

        )

        return (

            True,

            report,

            "Business insights generated successfully."

        )

    except Exception:

        current_app.logger.exception(

            "Business insights generation failed."

        )

        return (

            False,

            None,

            "Unable to generate business insights."

        )

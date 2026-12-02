
from services.data_processing import load_dataset
from services.dataset_service import get_dataset_path

from flask import current_app
from scipy import stats

import pandas as pd
import numpy as np
import math
import time
import warnings


# ==========================================
# MARKETNOVA AI - STATISTICAL ANALYSIS ENGINE
# Intelligence Beyond Data
# ==========================================

SIGNIFICANCE_LEVEL = 0.05

CONFIDENCE_LEVEL = 0.95

MAX_CORRELATION_COLUMNS = 30


# ==========================================
# SAFE NUMERIC CONVERSION
# ==========================================

def safe_number(value):

    try:

        value = float(value)

        if not math.isfinite(value):

            return None

        return round(value, 6)

    except (ValueError, TypeError, OverflowError):

        return None


# ==========================================
# PREPARE NUMERIC DATA
# ==========================================

def prepare_numeric_data(series):

    series = pd.to_numeric(
        series,
        errors="coerce"
    )

    series = series.replace(

        [np.inf, -np.inf],

        np.nan

    ).dropna()

    return series.to_numpy(
        dtype=float
    )


# ==========================================
# DISTRIBUTION ANALYSIS
# ==========================================

def analyze_distribution(series):

    values = prepare_numeric_data(series)

    if len(values) < 3:

        return {

            "status": "insufficient_data"

        }

    if np.all(values == values[0]):

        return {

            "status": "constant_values"

        }

    with warnings.catch_warnings():

        warnings.simplefilter("ignore")

        skewness = safe_number(
            stats.skew(values)
        )

        kurtosis = safe_number(
            stats.kurtosis(values)
        )

    if skewness is None:

        distribution = "Undetermined"

    elif skewness > 0.5:

        distribution = "Right-skewed"

    elif skewness < -0.5:

        distribution = "Left-skewed"

    else:

        distribution = "Approximately symmetric"

    return {

        "status": "completed",

        "sample_size": len(values),

        "distribution": distribution,

        "skewness": skewness,

        "kurtosis": kurtosis,

        "mean": safe_number(
            np.mean(values)
        ),

        "median": safe_number(
            np.median(values)
        ),

        "standard_deviation": safe_number(
            np.std(values, ddof=1)
        )

    }


# ==========================================
# NORMALITY TESTING
# ==========================================

def test_normality(series):

    values = prepare_numeric_data(series)

    if len(values) < 3:

        return {

            "status": "insufficient_data"

        }

    if np.all(values == values[0]):

        return {

            "status": "constant_values"

        }

    # Limit Shapiro-Wilk sample size.

    if len(values) > 5000:

        rng = np.random.default_rng(42)

        values = rng.choice(

            values,

            size=5000,

            replace=False

        )

    statistic, p_value = stats.shapiro(
        values
    )

    if not np.isfinite(p_value):

        return {

            "status": "undetermined"

        }

    return {

        "status": "completed",

        "test": "Shapiro-Wilk",

        "sample_size": len(values),

        "statistic": safe_number(statistic),

        "p_value": safe_number(p_value),

        "significance_level":
            SIGNIFICANCE_LEVEL,

        "normality_rejected":
            bool(p_value < SIGNIFICANCE_LEVEL),

        "conclusion": (

            "Evidence against normality"

            if p_value < SIGNIFICANCE_LEVEL

            else "Normality was not rejected"

        )

    }


# ==========================================
# CONFIDENCE INTERVAL
# ==========================================

def calculate_confidence_interval(series):

    values = prepare_numeric_data(series)

    count = len(values)

    if count < 2:

        return {

            "status": "insufficient_data"

        }

    mean = np.mean(values)

    standard_error = stats.sem(values)

    if standard_error == 0:

        lower = upper = mean

    else:

        lower, upper = stats.t.interval(

            CONFIDENCE_LEVEL,

            df=count - 1,

            loc=mean,

            scale=standard_error

        )

    return {

        "status": "completed",

        "confidence_level": 95,

        "sample_size": count,

        "mean": safe_number(mean),

        "standard_error":
            safe_number(standard_error),

        "lower_bound": safe_number(lower),

        "upper_bound": safe_number(upper)

    }


# ==========================================
# COEFFICIENT OF VARIATION
# ==========================================

def calculate_variability(series):

    values = prepare_numeric_data(series)

    if len(values) < 2:

        return {

            "status": "insufficient_data"

        }

    mean = np.mean(values)

    deviation = np.std(
        values,
        ddof=1
    )

    if mean <= 0 or np.any(values < 0):

        return {

            "status": "not_applicable",

            "reason":
                "Requires suitable positive ratio-scale data."

        }

    coefficient = (

        deviation / mean

    ) * 100

    return {

        "status": "completed",

        "coefficient_of_variation":
            safe_number(coefficient),

        "standard_deviation":
            safe_number(deviation),

        "mean": safe_number(mean)

    }


# ==========================================
# Z-SCORE OUTLIER ANALYSIS
# ==========================================

def analyze_z_scores(series):

    values = prepare_numeric_data(series)

    if len(values) < 3:

        return {

            "status": "insufficient_data"

        }

    if np.std(values) == 0:

        return {

            "status": "constant_values",

            "outlier_count": 0

        }

    z_scores = stats.zscore(values)

    mask = np.abs(z_scores) > 3

    outliers = values[mask]

    return {

        "status": "completed",

        "threshold": 3,

        "outlier_count": int(mask.sum()),

        "outlier_percentage": safe_number(

            len(outliers) / len(values) * 100

        ),

        "sample_outliers": [

            safe_number(value)

            for value in outliers[:10]

        ]

    }


# ==========================================
# PEARSON AND SPEARMAN CORRELATION
# ==========================================

def advanced_correlation(dataframe):

    numeric = dataframe.select_dtypes(
        include="number"
    )

    numeric = numeric.iloc[
        :, :MAX_CORRELATION_COLUMNS
    ]

    columns = list(numeric.columns)

    if len(columns) < 2:

        return {

            "columns": columns,

            "pearson": [],

            "spearman": [],

            "relationships": []

        }

    pearson = numeric.corr(

        method="pearson",

        min_periods=3

    )

    spearman = numeric.corr(

        method="spearman",

        min_periods=3

    )

    relationships = []

    for i in range(len(columns)):

        for j in range(i + 1, len(columns)):

            p = safe_number(
                pearson.iloc[i, j]
            )

            s = safe_number(
                spearman.iloc[i, j]
            )

            if p is None and s is None:

                continue

            if max(
                abs(p or 0),
                abs(s or 0)
            ) >= 0.70:

                relationships.append({

                    "column_1": columns[i],

                    "column_2": columns[j],

                    "pearson": p,

                    "spearman": s

                })

    relationships.sort(

        key=lambda item: max(

            abs(item["pearson"] or 0),

            abs(item["spearman"] or 0)

        ),

        reverse=True

    )

    return {

        "columns": columns,

        "pearson": [

            [safe_number(v) for v in row]

            for row in pearson.to_numpy()

        ],

        "spearman": [

            [safe_number(v) for v in row]

            for row in spearman.to_numpy()

        ],

        "relationships": relationships[:30]

    }


# ==========================================
# ONE-SAMPLE HYPOTHESIS TEST
# ==========================================

def one_sample_test(series, expected_mean):

    values = prepare_numeric_data(series)

    expected_mean = float(expected_mean)

    if not np.isfinite(expected_mean):

        raise ValueError(
            "Expected mean must be finite."
        )

    if len(values) < 2:

        return {

            "status": "insufficient_data"

        }

    if np.std(values) == 0:

        return {

            "status": "constant_values"

        }

    statistic, p_value = stats.ttest_1samp(

        values,

        popmean=expected_mean

    )

    if not np.isfinite(p_value):

        return {

            "status": "undetermined"

        }

    return {

        "status": "completed",

        "test": "One-sample t-test",

        "expected_mean": expected_mean,

        "observed_mean": safe_number(
            np.mean(values)
        ),

        "statistic": safe_number(statistic),

        "p_value": safe_number(p_value),

        "reject_null_hypothesis":
            bool(p_value < SIGNIFICANCE_LEVEL),

        "conclusion": (

            "Statistically significant difference"

            if p_value < SIGNIFICANCE_LEVEL

            else "Insufficient evidence of a difference"

        )

    }


# ==========================================
# AUTOMATIC STATISTICAL RECOMMENDATIONS
# ==========================================

def generate_recommendations(results):

    recommendations = []

    for column, analysis in results.items():

        distribution = analysis[
            "distribution"
        ]

        normality = analysis[
            "normality"
        ]

        outliers = analysis[
            "z_score_analysis"
        ]

        if distribution.get(
            "distribution"
        ) in ["Right-skewed", "Left-skewed"]:

            recommendations.append({

                "column": column,

                "category": "Distribution",

                "message": (

                    "Consider using median and "
                    "quartiles alongside the mean."

                )

            })

        if normality.get(
            "normality_rejected"
        ):

            recommendations.append({

                "column": column,

                "category": "Normality",

                "message": (

                    "Review statistical assumptions "
                    "before selecting a model."

                )

            })

        if outliers.get(
            "outlier_count", 0
        ) > 0:

            recommendations.append({

                "column": column,

                "category": "Outliers",

                "message": (

                    "Investigate unusual values "
                    "before modifying records."

                )

            })

    return recommendations[:100]


# ==========================================
# COMPLETE STATISTICAL REPORT
# ==========================================

def generate_statistical_report(dataframe):

    started = time.perf_counter()

    numeric = dataframe.select_dtypes(
        include="number"
    )

    results = {}

    for column in numeric.columns:

        series = numeric[column]

        results[column] = {

            "distribution":
                analyze_distribution(series),

            "normality":
                test_normality(series),

            "confidence_interval":
                calculate_confidence_interval(
                    series
                ),

            "variability":
                calculate_variability(series),

            "z_score_analysis":
                analyze_z_scores(series)

        }

    return {

        "numeric_column_count":
            len(numeric.columns),

        "column_analysis": results,

        "correlation_analysis":
            advanced_correlation(dataframe),

        "recommendations":
            generate_recommendations(results),

        "processing_time": round(

            time.perf_counter() - started,

            4

        )

    }


# ==========================================
# ANALYZE REGISTERED USER'S DATASET
# ==========================================

def analyze_user_statistics(user_id, public_id):

    try:

        path = get_dataset_path(

            user_id,

            public_id

        )

        dataframe = load_dataset(path)

        report = generate_statistical_report(
            dataframe
        )

        return (

            True,

            report,

            "Statistical analysis completed."

        )

    except Exception:

        current_app.logger.exception(
            "Statistical analysis failed."
        )

        return (

            False,

            None,

            "Unable to complete statistical analysis."

        )

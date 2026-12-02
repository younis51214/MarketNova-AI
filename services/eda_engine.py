
from datetime import datetime, timezone

from flask import current_app
from extensions import db
from dataset_models import DatasetAnalysis

from services.dataset_service import (
    get_owned_dataset,
    get_dataset_path,
    DatasetError
)

from services.data_processing import (
    load_dataset,
    generate_dataset_summary,
    ProcessingError
)

import pandas as pd
import numpy as np
import math
import time


# ==========================================
# MARKETNOVA AI - AUTOMATIC EDA ENGINE
# Intelligence Beyond Data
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
# NUMERICAL STATISTICAL ANALYSIS
# ==========================================

def analyze_numeric_columns(dataframe):

    results = {}

    numeric_data = dataframe.select_dtypes(
        include="number"
    )

    for column in numeric_data.columns:

        series = numeric_data[column].dropna()

        if series.empty:

            continue

        modes = series.mode()

        results[column] = {

            "count": int(series.count()),

            "mean": safe_number(series.mean()),

            "median": safe_number(series.median()),

            "mode": (
                safe_number(modes.iloc[0])
                if not modes.empty
                else None
            ),

            "standard_deviation":
                safe_number(series.std()),

            "variance":
                safe_number(series.var()),

            "minimum":
                safe_number(series.min()),

            "maximum":
                safe_number(series.max()),

            "sum":
                safe_number(series.sum()),

            "q1":
                safe_number(series.quantile(0.25)),

            "q2":
                safe_number(series.quantile(0.50)),

            "q3":
                safe_number(series.quantile(0.75)),

            "skewness":
                safe_number(series.skew()),

            "kurtosis":
                safe_number(series.kurt()),

            "zero_values":
                int((series == 0).sum()),

            "negative_values":
                int((series < 0).sum())

        }

    return results


# ==========================================
# CATEGORICAL DATA ANALYSIS
# ==========================================

def analyze_categorical_columns(dataframe):

    results = {}

    categorical_data = dataframe.select_dtypes(
        exclude="number"
    )

    for column in categorical_data.columns:

        series = categorical_data[column].dropna()

        if series.empty:

            continue

        frequencies = series.value_counts().head(10)

        top_values = []

        for value, count in frequencies.items():

            top_values.append({

                "value": str(value),

                "count": int(count),

                "percentage": round(

                    int(count) / len(series) * 100,

                    2

                )

            })

        results[column] = {

            "unique_values":
                int(series.nunique()),

            "most_frequent_value":
                str(frequencies.index[0]),

            "highest_frequency":
                int(frequencies.iloc[0]),

            "top_values": top_values

        }

    return results


# ==========================================
# MISSING VALUE ANALYSIS
# ==========================================

def analyze_missing_values(dataframe):

    results = {}

    total_rows = len(dataframe)

    for column in dataframe.columns:

        missing = int(
            dataframe[column].isna().sum()
        )

        if missing > 0:

            results[column] = {

                "missing_count": missing,

                "missing_percentage": round(

                    missing / total_rows * 100,

                    2

                )

            }

    return results


# ==========================================
# CORRELATION ANALYSIS
# ==========================================

def analyze_correlations(dataframe):

    numeric_data = dataframe.select_dtypes(
        include="number"
    )

    # Limit correlation analysis to 50 columns.

    numeric_data = numeric_data.iloc[:, :50]

    if len(numeric_data.columns) < 2:

        return {

            "columns": [],

            "matrix": [],

            "strong_relationships": []

        }

    correlation = numeric_data.corr(
        method="pearson",
        min_periods=3
    )

    columns = list(correlation.columns)

    matrix = [

        [

            safe_number(value)

            for value in row

        ]

        for row in correlation.to_numpy()

    ]

    relationships = []

    for i in range(len(columns)):

        for j in range(i + 1, len(columns)):

            value = safe_number(
                correlation.iloc[i, j]
            )

            if value is None:

                continue

            if abs(value) >= 0.70:

                relationships.append({

                    "column_1": columns[i],

                    "column_2": columns[j],

                    "correlation": value,

                    "relationship": (

                        "Positive"

                        if value > 0

                        else "Negative"

                    )

                })

    relationships.sort(

        key=lambda item: abs(
            item["correlation"]
        ),

        reverse=True

    )

    return {

        "columns": columns,

        "matrix": matrix,

        "strong_relationships":
            relationships[:20]

    }


# ==========================================
# OUTLIER DETECTION - IQR METHOD
# ==========================================

def detect_outliers(dataframe):

    results = {}

    numeric_data = dataframe.select_dtypes(
        include="number"
    )

    for column in numeric_data.columns:

        series = numeric_data[column].dropna()

        if len(series) < 4:

            continue

        q1 = series.quantile(0.25)

        q3 = series.quantile(0.75)

        iqr = q3 - q1

        if iqr <= 0 or not np.isfinite(iqr):

            continue

        lower_bound = q1 - 1.5 * iqr

        upper_bound = q3 + 1.5 * iqr

        outliers = series[

            (series < lower_bound)

            | (series > upper_bound)

        ]

        results[column] = {

            "q1": safe_number(q1),

            "q3": safe_number(q3),

            "iqr": safe_number(iqr),

            "lower_bound":
                safe_number(lower_bound),

            "upper_bound":
                safe_number(upper_bound),

            "outlier_count":
                int(len(outliers)),

            "outlier_percentage": round(

                len(outliers) / len(series) * 100,

                2

            ),

            "sample_outliers": [

                safe_number(value)

                for value in outliers.head(10)

            ]

        }

    return results


# ==========================================
# COMPLETE AUTOMATIC EDA REPORT
# ==========================================

def generate_eda_report(dataframe):

    started = time.perf_counter()

    summary = generate_dataset_summary(
        dataframe
    )

    report = {

        "dataset_summary": summary,

        "numeric_analysis":
            analyze_numeric_columns(dataframe),

        "categorical_analysis":
            analyze_categorical_columns(dataframe),

        "missing_value_analysis":
            analyze_missing_values(dataframe),

        "correlation_analysis":
            analyze_correlations(dataframe),

        "outlier_analysis":
            detect_outliers(dataframe)

    }

    report["processing_time"] = round(

        time.perf_counter() - started,

        4

    )

    return report


# ==========================================
# ANALYZE REGISTERED USER'S DATASET
# ==========================================

def run_dataset_eda(user_id, public_id):

    started = time.perf_counter()

    try:

        dataset = get_owned_dataset(
            user_id,
            public_id
        )

        if dataset is None:

            raise ProcessingError(
                "Dataset not found."
            )

        path = get_dataset_path(
            user_id,
            public_id
        )

        dataframe = load_dataset(path)

        report = generate_eda_report(
            dataframe
        )

        summary = report["dataset_summary"]

        now = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)


        # SAVE ANALYSIS RESULTS

        analysis = DatasetAnalysis(

            dataset_id=dataset.id,

            analysis_type="exploratory",

            column_information=
                summary["column_information"],

            statistical_summary={

                "numeric":
                    report["numeric_analysis"],

                "categorical":
                    report["categorical_analysis"]

            },

            missing_value_summary=
                report["missing_value_analysis"],

            correlation_matrix=
                report["correlation_analysis"],

            outlier_summary=
                report["outlier_analysis"],

            status="completed",

            completed_at=now,

            processing_time=round(

                time.perf_counter() - started,

                4

            )

        )

        db.session.add(analysis)


        # UPDATE DATASET INFORMATION

        dataset.row_count = summary["total_rows"]

        dataset.column_count = summary["total_columns"]

        dataset.missing_values = summary["missing_values"]

        dataset.duplicate_rows = summary["duplicate_rows"]

        dataset.numeric_columns = len(
            summary["numeric_columns"]
        )

        dataset.categorical_columns = len(
            summary["categorical_columns"]
        )

        dataset.data_quality_score = summary[
            "data_quality_score"
        ]

        dataset.status = "analyzed"

        dataset.analyzed_at = now

        db.session.commit()

        report["analysis_id"] = analysis.id

        return True, report, (
            "Exploratory data analysis completed."
        )


    except (DatasetError, ProcessingError) as error:

        db.session.rollback()

        return False, None, str(error)


    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "EDA processing failed."
        )

        return False, None, (
            "Unable to complete dataset analysis."
        )

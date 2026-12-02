
from services.data_processing import (
    load_dataset,
    generate_dataset_summary,
    normalize_columns,
    validate_dataframe,
    ProcessingError
)

from services.dataset_service import (
    get_dataset_path,
    DatasetError
)

from flask import current_app

import pandas as pd
import numpy as np
import re
import time


# ==========================================
# MARKETNOVA AI - DATA CLEANING ENGINE
# Intelligence Beyond Data
# ==========================================


class CleaningError(Exception):

    pass


# ==========================================
# DEFAULT CLEANING CONFIGURATION
# ==========================================

DEFAULT_OPTIONS = {

    "remove_duplicates": True,

    "remove_empty_rows": True,

    "remove_empty_columns": True,

    "normalize_text": True,

    "normalize_column_names": True,

    "numeric_missing_strategy": "median",

    "categorical_missing_strategy": "mode",

    "handle_outliers": False

}


# ==========================================
# NORMALIZE COLUMN NAMES
# ==========================================

def clean_column_names(dataframe):

    names = []

    for column in dataframe.columns:

        name = str(column).strip().lower()

        name = re.sub(
            r"[^\w]+",
            "_",
            name
        )

        name = name.strip("_")

        names.append(name)

    dataframe.columns = names

    return normalize_columns(dataframe)


# ==========================================
# NORMALIZE TEXT VALUES
# ==========================================

def normalize_text_values(dataframe):

    for column in dataframe.columns:

        series = dataframe[column]

        if (
            pd.api.types.is_object_dtype(series)
            or pd.api.types.is_string_dtype(series)
        ):

            dataframe[column] = series.map(

                lambda value: (
                    value.strip()
                    if isinstance(value, str)
                    else value
                )

            )

            dataframe[column] = (
                dataframe[column].replace(
                    r"^\s*$",
                    np.nan,
                    regex=True
                )
            )

    return dataframe


# ==========================================
# REMOVE EMPTY ROWS
# ==========================================

def remove_empty_rows(dataframe):

    before = len(dataframe)

    dataframe = dataframe.dropna(
        how="all"
    )

    removed = before - len(dataframe)

    return dataframe, removed


# ==========================================
# REMOVE EMPTY COLUMNS
# ==========================================

def remove_empty_columns(dataframe):

    before = len(dataframe.columns)

    dataframe = dataframe.dropna(
        axis=1,
        how="all"
    )

    removed = before - len(
        dataframe.columns
    )

    return dataframe, removed


# ==========================================
# REMOVE DUPLICATE RECORDS
# ==========================================

def remove_duplicate_records(dataframe):

    before = len(dataframe)

    dataframe = dataframe.drop_duplicates()

    removed = before - len(dataframe)

    return dataframe, removed


# ==========================================
# HANDLE MISSING NUMERIC VALUES
# ==========================================

def handle_numeric_missing(
    dataframe,
    strategy="median"
):

    allowed = {
        "mean",
        "median",
        "mode",
        "zero",
        "drop",
        "none"
    }

    if strategy not in allowed:

        raise CleaningError(
            "Invalid numeric cleaning strategy."
        )

    changes = []

    columns = dataframe.select_dtypes(
        include="number"
    ).columns

    for column in columns:

        series = dataframe[column]

        missing = int(series.isna().sum())

        if missing == 0 or strategy == "none":

            continue

        if strategy == "drop":

            dataframe = dataframe.dropna(
                subset=[column]
            )

        else:

            if strategy == "mean":

                value = series.mean()

            elif strategy == "median":

                value = series.median()

            elif strategy == "mode":

                modes = series.mode()

                if modes.empty:

                    continue

                value = modes.iloc[0]

            else:

                value = 0

            if pd.isna(value):

                continue

            dataframe[column] = (
                series.astype("float64")
                .fillna(value)
            )

        changes.append({

            "column": str(column),

            "strategy": strategy,

            "affected_values": missing

        })

    return dataframe, changes


# ==========================================
# HANDLE CATEGORICAL MISSING VALUES
# ==========================================

def handle_categorical_missing(
    dataframe,
    strategy="mode"
):

    allowed = {
        "mode",
        "unknown",
        "drop",
        "none"
    }

    if strategy not in allowed:

        raise CleaningError(
            "Invalid categorical cleaning strategy."
        )

    changes = []

    for column in dataframe.columns:

        series = dataframe[column]

        if not (

            pd.api.types.is_object_dtype(series)

            or pd.api.types.is_string_dtype(series)

            or isinstance(
                series.dtype,
                pd.CategoricalDtype
            )

        ):

            continue

        missing = int(series.isna().sum())

        if missing == 0 or strategy == "none":

            continue

        if strategy == "drop":

            dataframe = dataframe.dropna(
                subset=[column]
            )

        elif strategy == "mode":

            modes = series.mode()

            if modes.empty:

                continue

            dataframe[column] = series.fillna(
                modes.iloc[0]
            )

        elif strategy == "unknown":

            dataframe[column] = (
                series.astype("object")
                .fillna("Unknown")
            )

        changes.append({

            "column": str(column),

            "strategy": strategy,

            "affected_values": missing

        })

    return dataframe, changes


# ==========================================
# OPTIONAL OUTLIER TREATMENT
# ==========================================

def handle_numeric_outliers(dataframe):

    changes = []

    columns = dataframe.select_dtypes(
        include="number"
    ).columns

    for column in columns:

        series = dataframe[column]

        valid = series.dropna()

        if len(valid) < 4:

            continue

        q1 = valid.quantile(0.25)

        q3 = valid.quantile(0.75)

        iqr = q3 - q1

        if iqr <= 0 or not np.isfinite(iqr):

            continue

        lower = q1 - 1.5 * iqr

        upper = q3 + 1.5 * iqr

        count = int(

            (
                (series < lower)
                | (series > upper)
            ).sum()

        )

        if count == 0:

            continue

        dataframe[column] = (
            series.astype("float64")
            .clip(
                lower=lower,
                upper=upper
            )
        )

        changes.append({

            "column": str(column),

            "treated_outliers": count,

            "lower_bound": float(lower),

            "upper_bound": float(upper),

            "method": "IQR clipping"

        })

    return dataframe, changes


# ==========================================
# COMPLETE DATA CLEANING PIPELINE
# ==========================================

def clean_dataframe(dataframe, options=None):

    started = time.perf_counter()

    configuration = DEFAULT_OPTIONS.copy()

    if options is not None:

        if not isinstance(options, dict):

            raise CleaningError(
                "Invalid cleaning configuration."
            )

        unknown = set(options) - set(
            DEFAULT_OPTIONS
        )

        if unknown:

            raise CleaningError(
                "Unsupported cleaning option."
            )

        configuration.update(options)

    for key, default in DEFAULT_OPTIONS.items():

        if isinstance(default, bool):

            if not isinstance(
                configuration[key],
                bool
            ):

                raise CleaningError(
                    f"Invalid option: {key}"
                )


    # PRESERVE ORIGINAL DATAFRAME

    dataframe = dataframe.copy(deep=True)

    before = generate_dataset_summary(
        dataframe
    )

    operations = []


    # NORMALIZE COLUMN NAMES

    if configuration["normalize_column_names"]:

        dataframe = clean_column_names(
            dataframe
        )

        operations.append({

            "operation": "Column normalization"

        })


    # NORMALIZE TEXT

    if configuration["normalize_text"]:

        dataframe = normalize_text_values(
            dataframe
        )

        operations.append({

            "operation": "Text normalization"

        })


    # REMOVE EMPTY ROWS

    if configuration["remove_empty_rows"]:

        dataframe, removed = remove_empty_rows(
            dataframe
        )

        operations.append({

            "operation": "Empty row removal",

            "removed": removed

        })


    # REMOVE EMPTY COLUMNS

    if configuration["remove_empty_columns"]:

        dataframe, removed = remove_empty_columns(
            dataframe
        )

        operations.append({

            "operation": "Empty column removal",

            "removed": removed

        })


    # REMOVE DUPLICATES

    if configuration["remove_duplicates"]:

        dataframe, removed = (
            remove_duplicate_records(dataframe)
        )

        operations.append({

            "operation": "Duplicate removal",

            "removed": removed

        })


    # HANDLE NUMERIC MISSING VALUES

    dataframe, changes = handle_numeric_missing(

        dataframe,

        configuration[
            "numeric_missing_strategy"
        ]

    )

    operations.append({

        "operation": "Numeric missing values",

        "details": changes

    })


    # HANDLE CATEGORICAL MISSING VALUES

    dataframe, changes = (
        handle_categorical_missing(

            dataframe,

            configuration[
                "categorical_missing_strategy"
            ]

        )
    )

    operations.append({

        "operation": "Categorical missing values",

        "details": changes

    })


    # OPTIONAL OUTLIER TREATMENT

    if configuration["handle_outliers"]:

        dataframe, changes = (
            handle_numeric_outliers(dataframe)
        )

        operations.append({

            "operation": "Outlier treatment",

            "details": changes

        })


    # RESET INDEX AND VALIDATE RESULT

    dataframe = dataframe.reset_index(
        drop=True
    )

    dataframe = validate_dataframe(
        dataframe
    )


    # GENERATE AFTER-CLEANING REPORT

    after = generate_dataset_summary(
        dataframe
    )

    report = {

        "before": before,

        "after": after,

        "operations": operations,

        "configuration": configuration,

        "rows_removed": (

            before["total_rows"]

            - after["total_rows"]

        ),

        "columns_removed": (

            before["total_columns"]

            - after["total_columns"]

        ),

        "quality_improvement": round(

            after["data_quality_score"]

            - before["data_quality_score"],

            2

        ),

        "processing_time": round(

            time.perf_counter() - started,

            4

        )

    }

    return dataframe, report


# ==========================================
# CLEAN REGISTERED USER'S DATASET
# ==========================================

def clean_user_dataset(
    user_id,
    public_id,
    options=None
):

    try:

        path = get_dataset_path(
            user_id,
            public_id
        )

        dataframe = load_dataset(path)

        cleaned_data, report = clean_dataframe(

            dataframe,

            options

        )

        return (

            True,

            cleaned_data,

            report,

            "Dataset cleaned successfully."

        )

    except (
        DatasetError,
        ProcessingError,
        CleaningError
    ) as error:

        return False, None, None, str(error)

    except Exception:

        current_app.logger.exception(
            "Dataset cleaning failed."
        )

        return (

            False,

            None,

            None,

            "Unable to clean dataset."

        )

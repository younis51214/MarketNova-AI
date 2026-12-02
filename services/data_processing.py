
from pathlib import Path
from datetime import datetime, timezone

from flask import current_app
from extensions import db

from services.dataset_service import (
    get_owned_dataset,
    get_dataset_path,
    DatasetError
)

import pandas as pd
import numpy as np
import json
import time


# ==========================================
# MARKETNOVA AI - DATA PROCESSING ENGINE
# Intelligence Beyond Data
# ==========================================

MAX_ROWS = 100000

MAX_COLUMNS = 200

MAX_CELLS = 2000000

PREVIEW_ROWS = 20

MAX_MEMORY_MB = 128


# ==========================================
# CUSTOM PROCESSING ERROR
# ==========================================

class ProcessingError(Exception):

    pass


# ==========================================
# READ CSV DATASET
# ==========================================

def read_csv_dataset(path):

    try:

        return pd.read_csv(

            path,

            encoding="utf-8-sig",

            nrows=MAX_ROWS + 1,

            on_bad_lines="error"

        )

    except UnicodeDecodeError:

        raise ProcessingError(
            "CSV file must use UTF-8 encoding."
        )

    except pd.errors.EmptyDataError:

        raise ProcessingError(
            "CSV dataset is empty."
        )

    except pd.errors.ParserError:

        raise ProcessingError(
            "CSV contains invalid records."
        )


# ==========================================
# READ EXCEL DATASET
# ==========================================

def read_excel_dataset(path):

    try:

        return pd.read_excel(

            path,

            engine="openpyxl",

            sheet_name=0,

            nrows=MAX_ROWS + 1,

            engine_kwargs={
                "read_only": True,
                "data_only": True,
                "keep_links": False
            }

        )

    except Exception:

        raise ProcessingError(
            "Unable to read Excel workbook."
        )


# ==========================================
# READ JSON DATASET
# ==========================================

def read_json_dataset(path):

    try:

        with open(
            path,
            "r",
            encoding="utf-8-sig"
        ) as file:

            data = json.load(file)

        if isinstance(data, dict):

            if isinstance(data.get("data"), list):

                data = data["data"]

            elif isinstance(
                data.get("records"), list
            ):

                data = data["records"]

            else:

                data = [data]

        if not isinstance(data, list):

            raise ProcessingError(
                "JSON must contain records."
            )

        if len(data) > MAX_ROWS:

            raise ProcessingError(
                "JSON exceeds the row limit."
            )

        if not all(
            isinstance(item, dict)
            for item in data
        ):

            raise ProcessingError(
                "JSON records must be objects."
            )

        columns = set()

        for record in data:

            columns.update(record.keys())

            if len(columns) > MAX_COLUMNS:

                raise ProcessingError(
                    "JSON exceeds the column limit."
                )

            if any(
                isinstance(value, (dict, list))
                for value in record.values()
            ):

                raise ProcessingError(
                    "Nested JSON is not supported."
                )

        if len(data) * len(columns) > MAX_CELLS:

            raise ProcessingError(
                "JSON exceeds the cell limit."
            )

        return pd.DataFrame(data)

    except (
        json.JSONDecodeError,
        UnicodeDecodeError,
        RecursionError
    ):

        raise ProcessingError(
            "Invalid JSON dataset."
        )


# ==========================================
# NORMALIZE COLUMN NAMES
# ==========================================

def normalize_columns(dataframe):

    used_names = set()

    normalized = []

    for index, column in enumerate(
        dataframe.columns
    ):

        base_name = str(column).strip()

        if not base_name:

            base_name = f"Column_{index + 1}"

        name = base_name

        counter = 2

        while name in used_names:

            name = f"{base_name}_{counter}"

            counter += 1

        used_names.add(name)

        normalized.append(name)

    dataframe.columns = normalized

    return dataframe


# ==========================================
# VALIDATE DATAFRAME
# ==========================================

def validate_dataframe(dataframe):

    rows, columns = dataframe.shape

    if rows == 0 or columns == 0:

        raise ProcessingError(
            "Dataset contains no usable records."
        )

    if rows > MAX_ROWS:

        raise ProcessingError(
            "Maximum 100,000 rows are allowed."
        )

    if columns > MAX_COLUMNS:

        raise ProcessingError(
            "Maximum 200 columns are allowed."
        )

    if rows * columns > MAX_CELLS:

        raise ProcessingError(
            "Dataset exceeds 2 million cells."
        )

    memory_mb = (

        dataframe.memory_usage(
            deep=True
        ).sum()

        / (1024 * 1024)

    )

    if memory_mb > MAX_MEMORY_MB:

        raise ProcessingError(
            "Dataset exceeds processing memory limit."
        )

    return dataframe


# ==========================================
# UNIVERSAL DATASET READER
# ==========================================

def load_dataset(path):

    path = Path(path)

    if not path.is_file():

        raise ProcessingError(
            "Dataset file not found."
        )

    extension = path.suffix.lower()

    if extension == ".csv":

        dataframe = read_csv_dataset(path)

    elif extension == ".xlsx":

        dataframe = read_excel_dataset(path)

    elif extension == ".json":

        dataframe = read_json_dataset(path)

    else:

        raise ProcessingError(
            "Unsupported dataset format."
        )

    dataframe = normalize_columns(dataframe)

    dataframe = dataframe.replace(

        [np.inf, -np.inf],

        np.nan

    )

    return validate_dataframe(dataframe)


# ==========================================
# DETECT COLUMN DATA TYPES
# ==========================================

def detect_column_type(series):

    if pd.api.types.is_bool_dtype(series):

        return "Boolean"

    if pd.api.types.is_datetime64_any_dtype(
        series
    ):

        return "DateTime"

    if pd.api.types.is_integer_dtype(series):

        return "Integer"

    if pd.api.types.is_float_dtype(series):

        return "Decimal"

    if pd.api.types.is_numeric_dtype(series):

        return "Numeric"

    return "Categorical"


# ==========================================
# COLUMN INFORMATION
# ==========================================

def get_column_information(dataframe):

    information = []

    total_rows = len(dataframe)

    for column in dataframe.columns:

        series = dataframe[column]

        missing = int(series.isna().sum())

        unique = int(series.nunique(dropna=True))

        information.append({

            "name": str(column),

            "data_type": detect_column_type(
                series
            ),

            "original_type": str(series.dtype),

            "missing_values": missing,

            "missing_percentage": round(

                missing / total_rows * 100,

                2

            ),

            "unique_values": unique,

            "non_null_values": int(
                series.notna().sum()
            )

        })

    return information


# ==========================================
# CALCULATE DATA QUALITY SCORE
# ==========================================

def calculate_quality_score(dataframe):

    rows, columns = dataframe.shape

    total_cells = rows * columns

    missing_values = int(
        dataframe.isna().sum().sum()
    )

    duplicate_rows = int(
        dataframe.duplicated().sum()
    )

    completeness = (

        1 - missing_values / total_cells

    ) * 100

    uniqueness = (

        1 - duplicate_rows / rows

    ) * 100

    quality_score = (

        completeness * 0.70

        + uniqueness * 0.30

    )

    return {

        "quality_score": round(
            quality_score, 2
        ),

        "completeness": round(
            completeness, 2
        ),

        "uniqueness": round(
            uniqueness, 2
        )

    }


# ==========================================
# GENERATE DATASET PREVIEW
# ==========================================

def get_dataset_preview(dataframe):

    preview = dataframe.head(
        PREVIEW_ROWS
    )

    records = json.loads(

        preview.to_json(

            orient="records",

            date_format="iso"

        )

    )

    return {

        "columns": list(dataframe.columns),

        "records": records,

        "preview_rows": len(preview)

    }


# ==========================================
# GENERATE DATASET SUMMARY
# ==========================================

def generate_dataset_summary(dataframe):

    rows, columns = dataframe.shape

    missing_values = int(
        dataframe.isna().sum().sum()
    )

    duplicate_rows = int(
        dataframe.duplicated().sum()
    )

    numeric_columns = list(

        dataframe.select_dtypes(
            include="number"
        ).columns

    )

    categorical_columns = [

        column

        for column in dataframe.columns

        if detect_column_type(
            dataframe[column]
        ) == "Categorical"

    ]

    datetime_columns = [

        column

        for column in dataframe.columns

        if detect_column_type(
            dataframe[column]
        ) == "DateTime"

    ]

    boolean_columns = [

        column

        for column in dataframe.columns

        if detect_column_type(
            dataframe[column]
        ) == "Boolean"

    ]

    quality = calculate_quality_score(
        dataframe
    )

    memory_mb = round(

        dataframe.memory_usage(
            deep=True
        ).sum()

        / (1024 * 1024),

        4

    )

    return {

        "total_rows": int(rows),

        "total_columns": int(columns),

        "total_cells": int(rows * columns),

        "missing_values": missing_values,

        "duplicate_rows": duplicate_rows,

        "numeric_columns": numeric_columns,

        "categorical_columns": categorical_columns,

        "datetime_columns": datetime_columns,

        "boolean_columns": boolean_columns,

        "memory_mb": memory_mb,

        "data_quality_score": quality[
            "quality_score"
        ],

        "completeness": quality[
            "completeness"
        ],

        "uniqueness": quality[
            "uniqueness"
        ],

        "column_information":
            get_column_information(dataframe),

        "preview":
            get_dataset_preview(dataframe)

    }


# ==========================================
# PROCESS REGISTERED USER'S DATASET
# ==========================================

def process_dataset(user_id, public_id):

    dataset = None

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

        summary = generate_dataset_summary(
            dataframe
        )


        # UPDATE DATASET DATABASE RECORD

        dataset.row_count = summary[
            "total_rows"
        ]

        dataset.column_count = summary[
            "total_columns"
        ]

        dataset.missing_values = summary[
            "missing_values"
        ]

        dataset.duplicate_rows = summary[
            "duplicate_rows"
        ]

        dataset.numeric_columns = len(

            summary["numeric_columns"]

        )

        dataset.categorical_columns = len(

            summary["categorical_columns"]

        )

        dataset.data_quality_score = summary[
            "data_quality_score"
        ]

        dataset.status = "processed"

        dataset.updated_at = datetime.now(

            timezone.utc

        ).replace(tzinfo=None)

        db.session.commit()

        summary["processing_time"] = round(

            time.perf_counter() - started,

            4

        )

        return True, summary, (
            "Dataset processed successfully."
        )


    except (
        ProcessingError,
        DatasetError
    ) as error:

        db.session.rollback()

        return False, None, str(error)


    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Dataset processing failed."
        )

        return False, None, (
            "Unable to process dataset."
        )

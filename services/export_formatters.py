# ==============================================
# MARKETNOVA AI - SECURE EXPORT FORMATTERS
# Intelligence Beyond Data
# ==============================================

import io
import json
import math

from datetime import date, datetime
from decimal import Decimal

import numpy as np
import pandas as pd


MAX_EXPORT_ROWS = 100_000
MAX_EXPORT_COLUMNS = 200
MAX_EXPORT_CELLS = 2_000_000
MAX_EXPORT_BYTES = 50 * 1024 * 1024


class ExportFormatError(Exception):
    pass


# ==============================================
# VALIDATE DATASET
# ==============================================

def validate_dataframe(dataframe):

    if not isinstance(dataframe, pd.DataFrame):

        raise ExportFormatError(
            "Invalid dataset."
        )

    rows, columns = dataframe.shape

    if rows > MAX_EXPORT_ROWS:

        raise ExportFormatError(
            "Dataset exceeds export row limit."
        )

    if columns > MAX_EXPORT_COLUMNS:

        raise ExportFormatError(
            "Dataset exceeds export column limit."
        )

    if rows * columns > MAX_EXPORT_CELLS:

        raise ExportFormatError(
            "Dataset exceeds export processing limit."
        )


# ==============================================
# SPREADSHEET FORMULA INJECTION PROTECTION
# ==============================================

def sanitize_spreadsheet_value(value):

    if not isinstance(value, str):
        return value

    cleaned = value.lstrip()

    if (
        cleaned.startswith(("=", "+", "-", "@"))
        or value.startswith(("\t", "\r", "\n"))
    ):

        return "'" + value

    return value


def prepare_spreadsheet(dataframe):

    validate_dataframe(dataframe)

    safe = dataframe.copy()

    safe.columns = [

        sanitize_spreadsheet_value(str(column))

        for column in safe.columns

    ]

    for index in range(len(safe.columns)):

        series = safe.iloc[:, index]

        if not pd.api.types.is_numeric_dtype(series):

            safe.isetitem(

                index,

                series.map(sanitize_spreadsheet_value)

            )

    return safe


# ==============================================
# EXPORT SIZE VALIDATION
# ==============================================

def validate_export_size(content):

    if len(content) > MAX_EXPORT_BYTES:

        raise ExportFormatError(
            "Generated export exceeds file size limit."
        )

    return content


# ==============================================
# CSV EXPORT
# ==============================================

def generate_csv_export(dataframe):

    safe = prepare_spreadsheet(dataframe)

    content = safe.to_csv(

        index=False,

        lineterminator="\n"

    ).encode("utf-8-sig")

    return validate_export_size(content)


# ==============================================
# JSON VALUE NORMALIZATION
# ==============================================

def normalize_json(value):

    if value is None or value is pd.NA or value is pd.NaT:

        return None

    if isinstance(value, np.generic):

        return normalize_json(value.item())

    if isinstance(value, float):

        return value if math.isfinite(value) else None

    if isinstance(value, Decimal):

        return str(value) if value.is_finite() else None

    if isinstance(value, (datetime, date)):

        return value.isoformat()

    if isinstance(value, dict):

        return {

            str(key): normalize_json(item)

            for key, item in value.items()

        }

    if isinstance(value, (list, tuple, np.ndarray)):

        return [

            normalize_json(item)

            for item in value

        ]

    if isinstance(value, (str, int, bool)):

        return value

    raise ExportFormatError(
        "Unsupported report data type."
    )


# ==============================================
# JSON REPORT EXPORT
# ==============================================

def generate_json_export(report):

    if not isinstance(report, dict):

        raise ExportFormatError(
            "Invalid analysis report."
        )

    normalized = normalize_json(report)

    content = json.dumps(

        normalized,

        ensure_ascii=False,

        allow_nan=False,

        indent=2

    ).encode("utf-8")

    return validate_export_size(content)


# ==============================================
# PROFESSIONAL EXCEL EXPORT
# ==============================================

def generate_excel_export(dataframe):

    safe = prepare_spreadsheet(dataframe)

    output = io.BytesIO()

    with pd.ExcelWriter(

        output,

        engine="xlsxwriter",

        engine_kwargs={

            "options": {

                "strings_to_formulas": False,

                "strings_to_urls": False

            }

        }

    ) as writer:

        safe.to_excel(

            writer,

            sheet_name="Dataset",

            index=False

        )

        workbook = writer.book

        worksheet = writer.sheets["Dataset"]

        header = workbook.add_format({

            "bold": True,

            "font_color": "#FFFFFF",

            "bg_color": "#0F172A",

            "border": 1,

            "text_wrap": True,

            "valign": "vcenter"

        })

        for index, column in enumerate(safe.columns):

            worksheet.write_string(

                0,

                index,

                str(column),

                header

            )

            worksheet.set_column(

                index,

                index,

                min(max(len(str(column)) + 5, 16), 40)

            )

        worksheet.set_row(0, 30)

        worksheet.freeze_panes(1, 0)

        if len(safe.columns):

            worksheet.autofilter(

                0,

                0,

                len(safe),

                len(safe.columns) - 1

            )

        # Dataset overview worksheet

        overview = pd.DataFrame({

            "Metric": [

                "Total Rows",

                "Total Columns",

                "Missing Values",

                "Duplicate Rows"

            ],

            "Value": [

                len(dataframe),

                len(dataframe.columns),

                int(dataframe.isna().sum().sum()),

                int(dataframe.duplicated().sum())

            ]

        })

        overview.to_excel(

            writer,

            sheet_name="Overview",

            index=False

        )

        summary_sheet = writer.sheets["Overview"]

        summary_sheet.set_column("A:A", 28)

        summary_sheet.set_column("B:B", 20)

        summary_sheet.write("A1", "Metric", header)

        summary_sheet.write("B1", "Value", header)

        summary_sheet.freeze_panes(1, 0)


    return validate_export_size(
        output.getvalue()
    )
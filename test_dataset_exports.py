# MARKETNOVA AI - EXPORT ENGINE TESTS

import io
import json
import pandas as pd

from openpyxl import load_workbook

from services.export_formatters import (

    generate_csv_export,

    generate_excel_export,

    generate_json_export,

    sanitize_spreadsheet_value

)


dataset = pd.DataFrame({

    "Campaign": [

        "Google",

        "Facebook",

        "=1+1",

        "@SUM(A1:A2)"

    ],

    "Revenue": [

        15000,

        12000,

        8000,

        5000

    ],

    "Cost": [

        4000,

        3500,

        2000,

        1500

    ]

})


# CSV TEST

csv_content = generate_csv_export(dataset)

assert len(csv_content) > 0

assert "'=1+1" in csv_content.decode("utf-8-sig")

print("[PASS] CSV export generated.")


# EXCEL TEST

excel_content = generate_excel_export(dataset)

workbook = load_workbook(

    io.BytesIO(excel_content)

)

assert "Dataset" in workbook.sheetnames

assert "Overview" in workbook.sheetnames

assert workbook["Dataset"].max_row == 5

assert workbook["Dataset"]["A4"].data_type != "f"

print("[PASS] Excel workbook generated.")

print("[PASS] Excel overview worksheet generated.")

print("[PASS] Spreadsheet formula protection verified.")


# JSON TEST

report = {

    "total_rows": 4,

    "total_revenue": 40000,

    "missing_metric": float("nan")

}

json_content = generate_json_export(report)

result = json.loads(json_content)

assert result["total_rows"] == 4

assert result["total_revenue"] == 40000

assert result["missing_metric"] is None

print("[PASS] JSON report generated.")

print("[PASS] Invalid numeric values normalized.")


# SECURITY TEST

for value in [

    "=1+1",

    "+1+1",

    "-1+1",

    "@SUM(A1:A2)",

    "   =1+1",

    "\t=1+1"

]:

    assert sanitize_spreadsheet_value(value).startswith("'")


assert sanitize_spreadsheet_value(-100) == -100

print("[PASS] Formula injection protection.")

print("[PASS] Negative numeric values preserved.")


print("=" * 55)

print("ALL EXPORT ENGINE TESTS PASSED")

print("=" * 55)
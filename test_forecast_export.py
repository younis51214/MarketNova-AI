import csv
import io
import json
import shutil
import subprocess

from pathlib import Path
from datetime import date, timedelta


path = Path(
    "static/js/modules/predictive_intelligence.js"
)

source = path.read_text(encoding="utf-8")


assert "MARKETNOVA_FORECAST_EXPORT_V3" in source


node = shutil.which("node")


if not node:

    raise SystemExit(
        "Node.js is required for actual CSV execution tests."
    )


start = source.index(
    "    function buildForecastCSV("
)

end = source.index(
    '    $("forecastDownload").addEventListener',
    start
)


function = source[start:end]


def sample_forecast(horizon):

    start_date = date(2026, 1, 1)

    return {

        "status": "completed",

        "horizon_days": horizon,

        "forecast": [

            {

                "date": (
                    start_date + timedelta(days=index)
                ).isoformat(),

                "predicted_value": 2500 + index * 12.5
            }

            for index in range(horizon)
        ]
    }


def execute(payload):

    script = function + "\n" + """

const fs = require("fs");

const payload = JSON.parse(
    fs.readFileSync(0, "utf8")
);

try {

    process.stdout.write(
        buildForecastCSV(payload)
    );

} catch (error) {

    process.stderr.write(error.message);

    process.exitCode = 1;
}

"""

    return subprocess.run(

        [node, "-e", script],

        input=json.dumps(payload).encode("utf-8"),

        capture_output=True
    )


for horizon in (7, 14, 30, 60, 90):

    payload = sample_forecast(horizon)

    result = execute(payload)

    assert result.returncode == 0, result.stderr

    content = result.stdout.decode("utf-8")

    assert content.count("\r\n") == horizon + 1

    rows = list(
        csv.reader(
            io.StringIO(content)
        )
    )

    assert rows[0] == [
        "Date",
        "Predicted Revenue"
    ]

    assert len(rows) == horizon + 1

    for row, expected in zip(
        rows[1:],
        payload["forecast"]
    ):

        assert row[0] == expected["date"]

        assert row[1] == (
            f'{expected["predicted_value"]:.2f}'
        )

    print(
        f"[PASS] {horizon}-day CSV export: "
        f"{horizon} valid forecast rows."
    )


invalid_cases = []


payload = sample_forecast(7)

payload["forecast"][0]["date"] = "2026-02-30"

invalid_cases.append(
    ("Invalid calendar date", payload)
)


payload = sample_forecast(7)

payload["forecast"][0]["predicted_value"] = -100

invalid_cases.append(
    ("Negative revenue", payload)
)


payload = sample_forecast(7)

payload["forecast"][0]["predicted_value"] = "1000"

invalid_cases.append(
    ("Invalid numeric type", payload)
)


payload = sample_forecast(7)

payload["forecast"][0]["date"] = "=SUM(A1:A5)"

invalid_cases.append(
    ("CSV formula injection", payload)
)


payload = sample_forecast(7)

payload["forecast"].pop()

invalid_cases.append(
    ("Incorrect forecast row count", payload)
)


payload = sample_forecast(7)

payload["forecast"][1]["date"] = (
    payload["forecast"][0]["date"]
)

invalid_cases.append(
    ("Duplicate forecast date", payload)
)


payload = sample_forecast(7)

payload["status"] = "failed"

invalid_cases.append(
    ("Unsuccessful forecast", payload)
)


payload = sample_forecast(7)

payload["forecast"][0]["predicted_value"] = 1e25

invalid_cases.append(
    ("Excessive numeric value", payload)
)


for name, payload in invalid_cases:

    result = execute(payload)

    assert result.returncode != 0, name

    print(f"[PASS] {name} rejected.")


print("=" * 60)

print("ALL FORECAST CSV EXPORT TESTS PASSED")

print("=" * 60)
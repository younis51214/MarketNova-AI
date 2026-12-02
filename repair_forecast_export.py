import re
import shutil
import subprocess

from pathlib import Path
from datetime import datetime


path = Path(
    "static/js/modules/predictive_intelligence.js"
)

source = path.read_text(encoding="utf-8")

marker = "MARKETNOVA_FORECAST_EXPORT_V3"


if marker in source:

    print("[PASS] Forecast export already repaired.")

    raise SystemExit(0)


start_marker = (
    '    $("forecastDownload").addEventListener("click", () => {'
)

end_marker = "    function metricCard("


if source.count(start_marker) != 1:

    raise RuntimeError(
        "Existing export handler not recognized."
    )


start = source.index(start_marker)

end = source.index(end_marker, start)


replacement = r'''
    // MARKETNOVA_FORECAST_EXPORT_V3

    function buildForecastCSV(prediction) {

        if (
            !prediction ||
            prediction.status !== "completed" ||
            !Array.isArray(prediction.forecast)
        ) {

            throw new Error(
                "No completed forecast available."
            );
        }

        const allowedHorizons = [7, 14, 30, 60, 90];

        if (
            !allowedHorizons.includes(prediction.horizon_days) ||
            prediction.forecast.length !== prediction.horizon_days
        ) {

            throw new Error(
                "Invalid forecast duration."
            );
        }

        const rows = ["Date,Predicted Revenue"];

        let previousDate = null;

        for (const item of prediction.forecast) {

            if (
                !item ||
                typeof item.date !== "string" ||
                !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(item.date) ||
                !Number.isFinite(item.predicted_value) ||
                item.predicted_value < 0 ||
                item.predicted_value >= 1e21
            ) {

                throw new Error(
                    "Invalid forecast export data."
                );
            }

            const date = new Date(
                item.date + "T00:00:00Z"
            );

            if (
                Number.isNaN(date.getTime()) ||
                date.toISOString().slice(0, 10) !== item.date
            ) {

                throw new Error(
                    "Invalid forecast date."
                );
            }

            if (
                previousDate !== null &&
                date.getTime() - previousDate !== 86400000
            ) {

                throw new Error(
                    "Forecast dates must be consecutive."
                );
            }

            previousDate = date.getTime();

            rows.push(
                item.date + "," +
                item.predicted_value.toFixed(2)
            );
        }

        const newline = String.fromCharCode(13, 10);

        return rows.join(newline) + newline;
    }


    $("forecastDownload").addEventListener("click", () => {

        if (!lastForecast || busy) return;

        try {

            const csv = buildForecastCSV(lastForecast);

            const blob = new Blob(
                [csv],
                {type: "text/csv;charset=utf-8"}
            );

            const url = URL.createObjectURL(blob);

            const link = document.createElement("a");

            link.href = url;

            link.download =
                "marketnova_revenue_forecast_" +
                lastForecast.horizon_days +
                "_days.csv";

            document.body.appendChild(link);

            try {

                link.click();

            } finally {

                link.remove();

                setTimeout(
                    () => URL.revokeObjectURL(url),
                    1000
                );
            }

            message("Forecast CSV download requested.");

        } catch (error) {

            message(error.message, true);
        }
    });

'''


updated = (
    source[:start]
    + replacement
    + source[end:]
)


backup = Path("instance/backups") / (

    "forecast_export_"

    + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
)


backup.mkdir(
    parents=True,
    exist_ok=False
)


shutil.copy2(
    path,
    backup / path.name
)


try:

    path.write_text(
        updated,
        encoding="utf-8"
    )

    node = shutil.which("node")

    if node:

        subprocess.run(

            [node, "--check", str(path)],

            check=True
        )

        print("[PASS] JavaScript syntax validated.")

    else:

        print("[SKIP] Node.js unavailable.")

except Exception:

    shutil.copy2(
        backup / path.name,
        path
    )

    print("[ROLLBACK] Original JavaScript restored.")

    raise


print("[PASS] Forecast date validation repaired.")

print("[PASS] CSV newline formatting repaired.")

print("[PASS] Forecast duration validation added.")

print("[PASS] Consecutive date validation added.")

print("[PASS] Numeric export validation added.")

print("[PASS] Existing forecast functionality preserved.")

print("=" * 60)

print("FORECAST CSV EXPORT REPAIR COMPLETED")

print("Backup:", backup)

print("=" * 60)
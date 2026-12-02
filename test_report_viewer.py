import shutil
import subprocess

from pathlib import Path

from app import app


template = Path(
    "templates/modules/analysis_history.html"
).read_text(encoding="utf-8")


viewer = Path(
    "static/js/modules/report_viewer.js"
).read_text(encoding="utf-8")


history = Path(
    "static/js/modules/analysis_history.js"
).read_text(encoding="utf-8")


css = Path(
    "static/css/modules/report_viewer.css"
).read_text(encoding="utf-8")


assert "report_viewer.js" in template

assert "report_viewer.css" in template

print("[PASS] Report Viewer assets integrated.")


assert "MarketNovaReportViewer.render" in history

print("[PASS] History report renderer connected.")


assert "textContent" in viewer

assert "innerHTML" not in viewer

assert "outerHTML" not in viewer

assert "insertAdjacentHTML" not in viewer

assert "eval(" not in viewer

print("[PASS] Unsafe HTML rendering methods absent.")


assert "JSON.stringify" in viewer

assert "View JSON" in viewer

print("[PASS] JSON fallback configured.")


assert "window.print()" in viewer

assert "@media print" in css

print("[PASS] Print-friendly report configured.")


assert "@media (max-width: 768px)" in css

print("[PASS] Responsive report styles configured.")


assert "/static/images/logo.svg" in viewer

print("[PASS] Original MarketNova AI logo preserved.")


assert "X-CSRFToken" in history

assert "deleteRecord" in history

assert "encodeURIComponent(id)" in history

print("[PASS] Existing history controls preserved.")


node = shutil.which("node")


if node:

    for file in (

        "static/js/modules/report_viewer.js",

        "static/js/modules/analysis_history.js"

    ):

        subprocess.run(

            [node, "--check", file],

            check=True
        )

    print("[PASS] JavaScript syntax checks.")

else:

    print("[SKIP] Node.js unavailable.")


client = app.test_client()


for route in (

    "/static/js/modules/report_viewer.js",

    "/static/css/modules/report_viewer.css"

):

    response = client.get(route)

    assert response.status_code == 200

    assert response.data


print("[PASS] Report assets served successfully.")


assert client.get(
    "/analysis-history"
).status_code in (302, 401, 403)


assert client.get(
    "/api/analysis-history"
).status_code in (401, 403)


print("[PASS] Guest access protection.")


app.jinja_env.get_template(
    "modules/analysis_history.html"
)


print("[PASS] History template compilation.")


print("=" * 60)

print("REPORT VIEWER STATIC AND ROUTE TESTS PASSED")

print("=" * 60)
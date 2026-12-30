"""Downloads and diagnostic lines built only from sanitized execution data."""

import csv
import io
import json
from datetime import datetime
from html import escape
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZIP_DEFLATED, ZipFile


def log_lines(run):
    lines = [f"{run['created_at']} queued {run['kind']} {run['selection_id']}"]
    if run["started_at"]:
        lines.append(f"{run['started_at']} running")
    for result in run["results"]:
        lines.append(f"{result['id']} {result['status']} ({result['duration_ms']} ms)")
        for exchange in result["http"]:
            lines.append(f"  {exchange['method']} {exchange['path']} -> {exchange['status']} "
                         f"({exchange['elapsed_ms']:.0f} ms)")
        for issue in result["issues"]:
            lines.append(f"  {issue['category']}: {issue['reason']}")
    if run["finished_at"]:
        lines.append(f"{run['finished_at']} {run['status']}")
    if run["error_message"]:
        lines.append(run["error_message"])
    return lines


def render_report(run, format_name):
    if format_name == "json":
        return json.dumps(run, indent=2), "application/json"

    columns = ("id", "module", "status", "duration_ms", "error_category", "expected", "actual")
    rows = [
        [str(result[key]) if result[key] is not None else "" for key in columns]
        + ["; ".join(issue["reason"] for issue in result["issues"])]
        for result in run["results"]
    ]
    if format_name == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        prefix = (run["id"], run["status"], run["error_category"], run["error_message"])
        writer.writerow(("run_id", "run_status", "run_error_category", "run_error_message", *columns, "failure_reason"))
        for row in rows:
            writer.writerow((*prefix, *row))
        if not rows:
            writer.writerow((*prefix, *("",) * (len(columns) + 1)))
        return stream.getvalue(), "text/csv"

    headings = ("Test ID", "Module", "Status", "Duration (ms)", "Category", "Expected", "Actual", "Failure reason")
    header = "".join(f"<th scope='col'>{heading}</th>" for heading in headings)
    body = "".join("<tr>" + "".join(f"<td>{escape(value)}</td>" for value in row) + "</tr>" for row in rows)
    html = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>APIForge execution report</title></head>
<body>
<h1>APIForge execution report</h1>
<p>Execution <code>{escape(run['id'])}</code> · {escape(run['selection_id'])} · {run['status']}</p>
<p>{run['passed']} passed, {run['failed']} failed, {run['skipped']} skipped, {run['errors']} errors</p>
<p>{escape(run['error_message'] or '')}</p>
<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table>
</body>
</html>"""
    return html, "text/html"


def allure_archive(run):
    """Export recorded cases in Allure's test-result format with safe HTTP evidence."""
    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for result in run["results"]:
            case = uuid5(NAMESPACE_URL, result["id"])
            execution = uuid5(case, run["id"])
            source = f"{execution}-attachment.json"
            started = round(datetime.fromisoformat(result["started_at"]).timestamp() * 1000)
            archive.writestr(source, json.dumps(result["http"], indent=2))
            archive.writestr(f"{execution}-result.json", json.dumps({
                "uuid": str(execution), "historyId": str(case), "testCaseId": str(case),
                "fullName": result["id"], "name": result["name"], "stage": "finished",
                "status": "broken" if result["status"] == "error" else result["status"],
                "statusDetails": {"message": "; ".join(issue["reason"] for issue in result["issues"])},
                "start": started, "stop": started + round(result["duration_ms"]),
                "labels": [{"name": "suite", "value": result["module"]},
                           {"name": "framework", "value": "pytest"},
                           *({"name": "tag", "value": category} for category in result["categories"])],
                "attachments": [{"name": "HTTP request and response metadata", "source": source, "type": "application/json"}],
            }))
    return output.getvalue()

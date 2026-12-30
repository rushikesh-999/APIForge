"""Export selected, sanitized local evidence for the static dashboard."""

import argparse
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from uuid import UUID

from test_runner.engine import ROOT, _catalog
from test_runner.explorer import ENDPOINTS

PUBLIC_PATH = re.compile(
    r"/(?:auth/(?:login|logout|validate)|room/[0-9]*|booking/(?:[0-9]*|summary|unavailable)|"
    r"message/(?:[0-9]*(?:/read)?|count)|report/room/[0-9]+)"
)
HTTP_STATUS = re.compile(r"HTTP [1-5][0-9]{2}(?: or [1-5][0-9]{2})*")
OUTCOMES = {"passed", "failed", "error", "skipped"}
ISSUES = {"assertion_failure", "network_error", "automation_error", "skipped"}


def public_result(row, catalog):
    case = catalog[row["id"]]
    if row["status"] not in OUTCOMES:
        raise ValueError("An execution contains an unrecognized outcome.")

    def status_text(value):
        return value if isinstance(value, str) and HTTP_STATUS.fullmatch(value) else None

    expected = status_text(row.get("expected"))
    actual = status_text(row.get("actual"))
    issues = []
    for issue in row["issues"]:
        if issue["category"] not in ISSUES or issue["phase"] not in {"setup", "call", "teardown"}:
            continue
        observed = status_text(issue.get("actual"))
        wanted = status_text(issue.get("expected"))
        reason = f"Expected {wanted}. Observed {observed}." if wanted and observed else "See the recorded case status."
        issues.append({"category": issue["category"], "phase": issue["phase"], "reason": reason})

    return {**case, "status": row["status"], "started_at": row["started_at"], "duration_ms": row["duration_ms"],
            "expected": expected, "actual": actual, "issues": issues,
            "error_category": row["error_category"] if row["error_category"] in ISSUES else None,
            "http": [{key: exchange[key] for key in ("method", "path", "status", "elapsed_ms")}
                     for exchange in row["http"] if PUBLIC_PATH.fullmatch(exchange["path"])
                     and exchange["method"] in {"GET", "POST", "PUT", "DELETE"}]}


def public_run(db, run_id, catalog):
    row = db.execute("SELECT * FROM runs WHERE id=? AND status='completed'", (run_id,)).fetchone()
    if row is None:
        raise ValueError(f"Completed execution not found: {run_id}")
    if row["kind"] == "case" and row["selection_id"] not in catalog:
        raise ValueError("Selected case is not in the approved portfolio catalog.")
    if row["kind"] == "suite" and not re.fullmatch(r"all|smoke|regression|integration|module:[a-z_]+", row["selection_id"]):
        raise ValueError("Selected suite is not in the approved portfolio catalog.")
    results = [public_result(json.loads(item[0]), catalog) for item in db.execute(
        "SELECT data FROM results WHERE run_id=? ORDER BY rowid", (run_id,),
    )]
    totals = Counter(result["status"] for result in results)
    if not results or (totals["passed"], totals["failed"], totals["error"], totals["skipped"]) != (
        row["passed"], row["failed"], row["errors"], row["skipped"],
    ):
        raise ValueError("Stored results did not match the execution summary.")
    evaluated = len(results) - totals["skipped"]
    fields = ("id", "kind", "selection_id", "environment", "status", "created_at", "started_at", "finished_at",
              "duration_ms", "selected", "passed", "failed", "skipped", "errors", "pytest_exit_code")
    return {**{key: row[key] for key in fields}, "executed": len(results), "results": results,
            "pass_rate": round(totals["passed"] * 100 / evaluated, 2) if evaluated else None,
            "error_category": None, "error_message": None}


def public_defect(db, defect_id, runs):
    row = db.execute("SELECT * FROM defects WHERE id=?", (defect_id,)).fetchone()
    result = next((case for run in runs if row and run["id"] == row["run_id"]
                   for case in run["results"] if case["id"] == row["case_id"] and case["status"] == "failed"), None)
    if result is None or row["status"] not in {"New", "Open", "Confirmed", "Resolved", "Retest", "Closed"}:
        raise ValueError("Exported defects must be linked to a failed case in the selected runs.")
    original = json.loads(row["data"])
    if original["severity"] not in {"Critical", "High", "Medium", "Low"} or original["priority"] not in {"High", "Medium", "Low"}:
        raise ValueError("Unexpected defect severity or priority.")
    # Use approved test metadata and observed HTTP codes, rather than publishing free-text notes.
    return {"id": row["id"], "title": result["name"], "module": result["module"],
            "severity": original["severity"], "priority": original["priority"], "environment": "local",
            "steps": "Execute the linked case against the isolated Restful Booker sandbox.",
            "expected": result["expected"] or result["expected_behavior"] or "See the approved case.",
            "actual": result["actual"] or result["status"], "evidence": "See the linked recorded HTTP evidence.",
            **{key: row[key] for key in ("status", "created_at", "updated_at", "run_id", "case_id")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--run", action="append", type=UUID, required=True)
    parser.add_argument("--defect", action="append", type=UUID, default=[])
    parser.add_argument("--output", type=Path, default=ROOT / "dashboard/src/portfolio-snapshot.json")
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Select an existing runner history database.")

    catalog = _catalog()
    with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        runs = sorted((public_run(db, str(item), catalog) for item in dict.fromkeys(args.run)),
                      key=lambda run: run["created_at"], reverse=True)
        defects = [public_defect(db, str(item), runs) for item in dict.fromkeys(args.defect)]

    snapshot = {"version": 1, "recorded_at": max(run["finished_at"] for run in runs),
                "target": "Restful Booker Platform 2.2", "cases": list(catalog.values()),
                "runs": runs, "defects": defects, "endpoints": [asdict(endpoint) for endpoint in ENDPOINTS.values()]}
    args.output.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Exported {len(runs)} recorded runs, {sum(run['executed'] for run in runs)} results, and {len(defects)} linked defects.")


if __name__ == "__main__":
    main()

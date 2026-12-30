"""SQLite execution history and admission checks."""

import json
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from time import time
from uuid import uuid4

RATE_LIMIT = 3
RATE_WINDOW_SECONDS = 15


class RunBusy(Exception):
    pass


class RateLimited(Exception):
    def __init__(self, retry_after):
        self.retry_after = retry_after


def timestamp(value=None):
    if value is None:
        value = time()
    return datetime.fromtimestamp(value, timezone.utc).isoformat()


@contextmanager
def exclusive_runner(data_dir):
    """Reserve this history directory for one server process during its lifespan."""
    data_dir.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(data_dir / "runner-lock.sqlite3", timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            raise RuntimeError("The execution history directory is already in use or unavailable.") from error
        yield


class History:
    def __init__(self, data_dir):
        self.path = data_dir / "history.sqlite3"

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as connection, connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection

    def initialize(self):
        with self.connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL CHECK(kind IN ('suite', 'case')),
                    selection_id TEXT NOT NULL,
                    environment TEXT NOT NULL CHECK(environment = 'local'),
                    status TEXT NOT NULL CHECK(status IN ('queued', 'running', 'completed', 'failed')),
                    created_at TEXT NOT NULL,
                    admitted_at REAL NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    duration_ms INTEGER,
                    selected INTEGER NOT NULL,
                    passed INTEGER NOT NULL DEFAULT 0,
                    failed INTEGER NOT NULL DEFAULT 0,
                    skipped INTEGER NOT NULL DEFAULT 0,
                    errors INTEGER NOT NULL DEFAULT 0,
                    pytest_exit_code INTEGER,
                    error_category TEXT,
                    error_message TEXT
                );
                CREATE INDEX IF NOT EXISTS runs_by_admission ON runs(admitted_at DESC);
                CREATE UNIQUE INDEX IF NOT EXISTS one_active_run ON runs((1))
                    WHERE status IN ('queued', 'running');
                CREATE TABLE IF NOT EXISTS results (
                    run_id TEXT NOT NULL REFERENCES runs(id),
                    case_id TEXT NOT NULL,
                    data TEXT NOT NULL,
                    PRIMARY KEY (run_id, case_id)
                );
                CREATE INDEX IF NOT EXISTS results_by_case ON results(case_id);
                CREATE TABLE IF NOT EXISTS defects (
                    id TEXT PRIMARY KEY,
                    run_id TEXT REFERENCES runs(id),
                    case_id TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    data TEXT NOT NULL
                );
            """)
            db.execute("""
                UPDATE runs
                SET status='failed', finished_at=?, error_category='interrupted',
                    error_message='The server restarted before the execution finished.'
                WHERE status IN ('queued', 'running')
            """, (timestamp(),))

    def admit(self, kind, selection_id, selected):
        now = time()
        run_id = str(uuid4())
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM runs WHERE status IN ('queued', 'running')").fetchone():
                raise RunBusy
            recent = db.execute("""
                SELECT COUNT(*), MIN(admitted_at) FROM runs WHERE admitted_at > ?
            """, (now - RATE_WINDOW_SECONDS,)).fetchone()
            if recent[0] >= RATE_LIMIT:
                raise RateLimited(max(1, int(recent[1] + RATE_WINDOW_SECONDS - now) + 1))
            db.execute("""
                INSERT INTO runs (id, kind, selection_id, environment, status, created_at, admitted_at, selected)
                VALUES (?, ?, ?, 'local', 'queued', ?, ?, ?)
            """, (run_id, kind, selection_id, timestamp(now), now, selected))
            return self._public_row(db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())

    def start(self, run_id):
        with self.connect() as db:
            db.execute("UPDATE runs SET status='running', started_at=? WHERE id=? AND status='queued'",
                       (timestamp(), run_id))

    def finish(self, run_id, rows, elapsed_ms, exit_code=None, error_category=None, error_message=None):
        counts = Counter(row["status"] for row in rows)
        with self.connect() as db:
            db.executemany("INSERT INTO results (run_id, case_id, data) VALUES (?, ?, ?)",
                           [(run_id, row["id"], json.dumps(row)) for row in rows])
            db.execute("""
                UPDATE runs SET status=?, finished_at=?, duration_ms=?,
                    passed=?, failed=?, skipped=?, errors=?, pytest_exit_code=?, error_category=?, error_message=?
                WHERE id=? AND status IN ('queued', 'running')
            """, (
                "failed" if error_category else "completed", timestamp(), elapsed_ms,
                counts["passed"], counts["failed"], counts["skipped"], counts["error"],
                exit_code, error_category, error_message, run_id,
            ))

    @staticmethod
    def _public_row(row):
        run = dict(row)
        run.pop("admitted_at")
        run["executed"] = sum(run[key] for key in ("passed", "failed", "skipped", "errors"))
        denominator = run["executed"] - run["skipped"]
        run["pass_rate"] = round(run["passed"] * 100 / denominator, 2) if denominator else None
        return run

    def list(self, limit, offset):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM runs ORDER BY admitted_at DESC LIMIT ? OFFSET ?", (limit, offset))
            return [self._public_row(row) for row in rows]

    def get(self, run_id):
        with self.connect() as db:
            # Read the summary and test rows from the same SQLite snapshot.
            db.execute("BEGIN")
            row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            if row is None:
                return None
            run = self._public_row(row)
            run["results"] = [
                json.loads(result["data"])
                for result in db.execute("SELECT data FROM results WHERE run_id=? ORDER BY rowid", (run_id,))
            ]
            return run

    def latest_cases(self):
        with self.connect() as db:
            rows = db.execute("""
                SELECT case_id, run_id, data FROM (
                    SELECT results.*, ROW_NUMBER() OVER (
                        PARTITION BY results.case_id ORDER BY runs.admitted_at DESC
                    ) AS position FROM results JOIN runs ON runs.id = results.run_id
                ) WHERE position = 1
            """)
            return {row["case_id"]: {"run_id": row["run_id"], "status": json.loads(row["data"])["status"]}
                    for row in rows}

    def recurring_failures(self, limit):
        with self.connect() as db:
            rows = db.execute("""
                SELECT results.case_id, results.run_id, results.data FROM results
                JOIN (SELECT id, admitted_at FROM runs WHERE status='completed'
                      ORDER BY admitted_at DESC LIMIT ?) recent ON recent.id=results.run_id
                WHERE json_extract(results.data, '$.status') IN ('failed', 'error')
                ORDER BY recent.admitted_at DESC
            """, (limit,))
            failures = {}
            for row in rows:
                result = json.loads(row["data"])
                case = failures.setdefault(row["case_id"], {
                    "case_id": row["case_id"], "run_id": row["run_id"], "name": result["name"],
                    "module": result["module"], "count": 0,
                })
                case["count"] += 1
            return sorted(failures.values(), key=lambda case: (-case["count"], case["case_id"]))

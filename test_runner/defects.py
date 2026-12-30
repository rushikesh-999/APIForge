"""Manually recorded local defects and their execution links."""

import json
import os
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, StringConstraints

from test_runner.engine import MODULES
from test_runner.storage import timestamp

router = APIRouter(prefix="/api/defects", tags=["Defects"])
STATUSES = Literal["New", "Open", "Confirmed", "Resolved", "Retest", "Closed"]
MODULE_CHOICES = set(MODULES) | {"message", "branding", "report", "availability"}
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class DefectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=160)]
    module: Annotated[str, StringConstraints(max_length=40)]
    severity: Literal["Critical", "High", "Medium", "Low"]
    priority: Literal["High", "Medium", "Low"]
    steps: Text
    expected: Text
    actual: Text
    evidence: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ""
    run_id: UUID | None = None
    case_id: Annotated[str, StringConstraints(max_length=300)] | None = None


class DefectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: STATUSES


def _public_defect(row):
    return {**json.loads(row["data"]), **{key: row[key] for key in (
        "id", "status", "created_at", "updated_at", "run_id", "case_id",
    )}, "environment": "local"}


@router.get("")
def list_defects(request: Request, limit: Annotated[int, Query(ge=1, le=100)] = 50,
                 offset: Annotated[int, Query(ge=0)] = 0):
    with request.app.state.engine.history.connect() as db:
        return [_public_defect(row) for row in db.execute(
            "SELECT * FROM defects ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset),
        )]


@router.post("", status_code=201)
def create_defect(selection: DefectRequest, request: Request):
    engine = request.app.state.engine
    if selection.module not in MODULE_CHOICES:
        raise HTTPException(422, "Choose a known module.")
    if selection.case_id and selection.case_id not in engine.cases and not selection.run_id:
        raise HTTPException(422, "Choose a known test case.")
    run_id = str(selection.run_id) if selection.run_id else None
    if run_id:
        run = engine.history.get(run_id)
        if not run or (selection.case_id and not any(row["id"] == selection.case_id for row in run["results"])):
            raise HTTPException(422, "The selected execution does not contain this case.")
    data = selection.model_dump(exclude={"run_id", "case_id"})
    secret = os.getenv("APIFORGE_RBP_PASSWORD")
    if secret:
        for field in ("title", "steps", "expected", "actual", "evidence"):
            data[field] = data[field].replace(secret, "[redacted]")
    defect_id = str(uuid4())
    now = timestamp()
    with engine.history.connect() as db:
        db.execute("INSERT INTO defects VALUES (?, ?, ?, 'New', ?, ?, ?)",
                   (defect_id, run_id, selection.case_id, now, now, json.dumps(data)))
        return _public_defect(db.execute("SELECT * FROM defects WHERE id=?", (defect_id,)).fetchone())


@router.patch("/{defect_id}")
def update_defect(defect_id: UUID, update: DefectUpdate, request: Request):
    with request.app.state.engine.history.connect() as db:
        updated = db.execute("UPDATE defects SET status=?, updated_at=? WHERE id=?",
                             (update.status, timestamp(), str(defect_id)))
        if updated.rowcount == 0:
            raise HTTPException(404, "Defect not found.")
        return _public_defect(db.execute("SELECT * FROM defects WHERE id=?", (str(defect_id),)).fetchone())

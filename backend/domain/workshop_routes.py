from typing import Literal

from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import control_pairings, loans, strokes, tooth_checks, workshop_reads
from domain.contracts import ControlPairingEntry, ControlStrokeEntry, LessonEntry, StrokeEntry, ToothReport

router = APIRouter(tags=["Classroom checkout and tooth review"])


@router.post("/loans", status_code=201)
def start_lesson(body: LessonEntry, user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return loans.open_loan(conn, body, user["id"])


@router.get("/loans/{loan_id}")
def read_lesson(loan_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return workshop_reads.detail(conn, loan_id)


@router.post("/loans/{loan_id}/strokes", status_code=202)
def score_stroke(loan_id: int, body: StrokeEntry, user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return strokes.request(conn, loan_id, body, user["id"])


@router.post("/strokes/{stroke_id}/tooth-checks", status_code=201)
def inspect(stroke_id: int, body: ToothReport, user=Depends(allow("admin"))):
    with transaction() as conn:
        return tooth_checks.verify(conn, stroke_id, body, user["id"])


@router.post("/loans/{loan_id}/control-pairings", status_code=201)
def pair_control(loan_id: int, body: ControlPairingEntry, user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return control_pairings.open_pairing(conn, loan_id, body, user["id"])


@router.get("/loans/{loan_id}/control-pairings")
def list_pairings(loan_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return workshop_reads.pairings(conn, loan_id)


@router.get("/control-pairings/{pairing_id}")
def read_pairing(pairing_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return workshop_reads.pairing_detail(conn, pairing_id)


@router.post("/control-pairings/{pairing_id}/{role}/strokes", status_code=202)
def submit_control_stroke(
    pairing_id: int,
    role: Literal["test", "control"],
    body: ControlStrokeEntry,
    user=Depends(allow("admin", "operator")),
):
    with transaction() as conn:
        return control_pairings.add_stroke(conn, pairing_id, role, body, user["id"])


@router.post("/loans/{loan_id}/return")
def return_to_rack(loan_id: int, user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return loans.close(conn, loan_id, user["id"])

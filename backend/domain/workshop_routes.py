from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import loans, strokes, tooth_checks, workshop_reads
from domain.contracts import LessonEntry, StrokeEntry, ToothReport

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


@router.post("/loans/{loan_id}/return")
def return_to_rack(loan_id: int, user=Depends(allow("admin", "operator"))):
    with transaction() as conn:
        return loans.close(conn, loan_id, user["id"])

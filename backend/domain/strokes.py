from psycopg.types.json import Jsonb

from core.errors import DomainError
from core.jobs import enqueue
from domain import loans, reference, stock


def find(conn, stroke_id):
    row = conn.execute("SELECT * FROM workshop_strokes WHERE id=%s", (stroke_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Classroom stroke was not found")
    return row


def request(conn, loan_id, body, actor):
    loan = loans.find(conn, loan_id)
    comb = stock.comb(conn, loan["comb_code"], lock=True)
    if loans.find(conn, loan_id)["state"] != "active" or loan["attendant"] != actor:
        raise DomainError(409, "An active loan held by the current attendant is required")
    if comb["state"] not in {"loaned", "retest"}:
        raise DomainError(409, "This comb must pass an independent tooth review before another stroke")
    if comb["state"] == "retest":
        raise DomainError(
            409,
            "After debris is cleared, retest runs through a same-profile control pairing",
        )
    initial = stock.fiber(conn, loan["initial_fiber"])
    sample = stock.fiber(conn, body.fiber_code)
    if comb["state"] == "loaned" and sample["code"] != initial["code"]:
        raise DomainError(409, "The first practice stroke must use the issued fiber lock")
    prior = conn.execute(
        "SELECT ordinal,state FROM workshop_strokes WHERE loan_id=%s ORDER BY ordinal DESC LIMIT 1",
        (loan_id,),
    ).fetchone()
    if prior is not None and prior["state"] == "queued":
        raise DomainError(409, "The previous stroke is still queued")
    index = prior["ordinal"] + 1 if prior else 1
    if index > 6:
        raise DomainError(409, "The loan has reached its diagnostic stroke limit")
    rows = reference.cohort(conn, comb["profile"], sample["fiber_type"])
    job = enqueue(conn, "score-stroke", {"loan_id": loan_id})
    conn.execute(
        "INSERT INTO workshop_strokes(loan_id,ordinal,fiber_code,force_newtons,model_rows,job_id) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (loan_id, index, sample["code"], body.force_newtons, Jsonb(rows), job["id"]),
    )
    return job

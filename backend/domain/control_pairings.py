from psycopg.types.json import Jsonb

from core.errors import DomainError
from core.jobs import enqueue
from domain import loans, reference, stock


def find(conn, pairing_id, *, lock=False):
    query = "SELECT * FROM control_pairings WHERE id=%s" + (" FOR UPDATE" if lock else "")
    row = conn.execute(query, (pairing_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Control pairing not found")
    return row


def _loan_history(conn, loan_id):
    """Fiber codes and lots this loan has already consumed, across both stroke tables."""
    codes = {
        row["fiber_code"]
        for row in conn.execute(
            "SELECT fiber_code FROM workshop_strokes WHERE loan_id=%s", (loan_id,)
        ).fetchall()
    }
    lots = set()
    for code in codes:
        lots.add(stock.fiber(conn, code)["lot"])
    prior = conn.execute(
        "SELECT test_fiber_code, control_fiber_code FROM control_pairings WHERE loan_id=%s",
        (loan_id,),
    ).fetchall()
    for row in prior:
        for code in (row["test_fiber_code"], row["control_fiber_code"]):
            codes.add(code)
            lots.add(stock.fiber(conn, code)["lot"])
    return codes, lots


def open_pairing(conn, loan_id, body, actor):
    """Register a pairing and occupy the control comb in one transaction.

    Row locks plus the partial unique indexes make the first registration win:
    a comb already locked by another open pairing rejects the later request.
    """
    loan = loans.find(conn, loan_id)
    if loan["state"] != "active" or loan["attendant"] != actor:
        raise DomainError(409, "An active loan held by the current attendant is required")
    test_comb = stock.comb(conn, loan["comb_code"], lock=True)
    if test_comb["state"] != "retest":
        raise DomainError(409, "A control pairing starts after debris is cleared and the comb is in retest")
    control = stock.comb(conn, body.control_comb_code, lock=True)
    if control["code"] == test_comb["code"]:
        raise DomainError(409, "The control comb must be a different comb")
    if control["state"] != "rack":
        raise DomainError(409, "The control comb must be available on the tool rack")
    if control["profile"] != test_comb["profile"]:
        raise DomainError(409, "The control comb must have the same tooth profile")

    test_fiber = stock.fiber(conn, body.test_fiber_code)
    control_fiber = stock.fiber(conn, body.control_fiber_code)
    if test_fiber["code"] == control_fiber["code"]:
        raise DomainError(409, "Each comb needs its own new fiber lock from the same batch")
    if test_fiber["lot"] != control_fiber["lot"]:
        raise DomainError(409, "The two new fiber locks must come from the same batch")
    initial = stock.fiber(conn, loan["initial_fiber"])
    if (test_fiber["fiber_type"] != initial["fiber_type"]
            or control_fiber["fiber_type"] != initial["fiber_type"]
            or test_fiber["nominal_length_mm"] != initial["nominal_length_mm"]
            or control_fiber["nominal_length_mm"] != initial["nominal_length_mm"]):
        raise DomainError(409, "Both new locks must match the initial fiber type and length")

    used_codes, used_lots = _loan_history(conn, loan_id)
    if test_fiber["code"] in used_codes or control_fiber["code"] in used_codes:
        raise DomainError(409, "A pairing must use brand-new fiber locks never used by this loan")
    if test_fiber["lot"] in used_lots:
        raise DomainError(409, "A repeat pairing must switch to a fresh fiber lot")

    duplicate = conn.execute(
        "SELECT 1 FROM control_pairings WHERE loan_id=%s AND state='open' LIMIT 1", (loan_id,),
    ).fetchone()
    if duplicate is not None:
        raise DomainError(409, "This loan already has an open control pairing")

    # Frozen once: both curves in every retry of this pairing share this reference snapshot.
    rows = reference.cohort(conn, test_comb["profile"], test_fiber["fiber_type"])
    pairing = conn.execute(
        "INSERT INTO control_pairings(loan_id,control_comb_code,test_fiber_code,control_fiber_code,"
        "reference_rows) VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (loan_id, control["code"], test_fiber["code"], control_fiber["code"], Jsonb(rows)),
    ).fetchone()
    stock.set_state(conn, control["code"], "control")
    return pairing


def add_stroke(conn, pairing_id, role, body, actor):
    # Lock the pairing so worker finalization cannot interleave with a resubmission.
    pairing = find(conn, pairing_id, lock=True)
    loan = loans.find(conn, pairing["loan_id"])
    if loan["state"] != "active" or loan["attendant"] != actor:
        raise DomainError(409, "An active loan held by the current attendant is required")
    if pairing["state"] != "open":
        raise DomainError(409, "This control pairing is already judged")
    test_comb = stock.comb(conn, loan["comb_code"], lock=True)
    control = stock.comb(conn, pairing["control_comb_code"], lock=True)
    if test_comb["state"] != "retest" or control["state"] != "control":
        raise DomainError(409, "The control pairing has lost its workshop context")
    fiber_code = pairing["test_fiber_code"] if role == "test" else pairing["control_fiber_code"]
    existing = conn.execute(
        "SELECT id,state,job_id FROM control_strokes WHERE pairing_id=%s AND role=%s",
        (pairing_id, role),
    ).fetchone()
    if existing is not None and existing["state"] not in {"queued", "blocked"}:
        raise DomainError(409, "This curve has already been scored for the pairing")
    if existing is not None:
        # Resuming an interrupted scoring: keep the pairing and do not occupy the control comb again.
        if existing["job_id"] is not None:
            conn.execute(
                "UPDATE jobs SET status='failed',error='Superseded by retry',completed_at=now() "
                "WHERE id=%s AND status='queued'", (existing["job_id"],),
            )
        job = enqueue(conn, "score-control", {"pairing_id": pairing_id, "role": role})
        conn.execute(
            "UPDATE control_strokes SET force_newtons=%s,job_id=%s,state='queued',"
            "distance_squared=NULL,distance_limit=NULL,feature_digest=NULL WHERE id=%s",
            (body.force_newtons, job["id"], existing["id"]),
        )
        return job
    job = enqueue(conn, "score-control", {"pairing_id": pairing_id, "role": role})
    conn.execute(
        "INSERT INTO control_strokes(pairing_id,role,fiber_code,force_newtons,job_id,state) "
        "VALUES (%s,%s,%s,%s,%s,'queued')",
        (pairing_id, role, fiber_code, body.force_newtons, job["id"]),
    )
    return job


def finalize(conn, pairing_id):
    """Judge only once both curves are scored; release the control comb either way."""
    pairing = find(conn, pairing_id, lock=True)
    if pairing["state"] != "open":
        return pairing
    rows = conn.execute(
        "SELECT role,state FROM control_strokes WHERE pairing_id=%s", (pairing_id,),
    ).fetchall()
    if len(rows) != 2 or any(row["state"] in {"pending", "queued", "blocked"} for row in rows):
        return pairing
    verdict = {row["role"]: row["state"] for row in rows}
    if verdict["control"] != "nominal":
        new_state = "control_failed"
    elif verdict["test"] == "nominal":
        new_state = "test_passed"
    else:
        new_state = "test_failed"
    pairing = conn.execute(
        "UPDATE control_pairings SET state=%s,closed_at=now() WHERE id=%s RETURNING *",
        (new_state, pairing_id),
    ).fetchone()
    loan = loans.find(conn, pairing["loan_id"])
    stock.set_state(conn, pairing["control_comb_code"], "rack")
    if new_state == "test_passed":
        stock.set_state(conn, loan["comb_code"], "returnable")
    # control_failed and test_failed leave the tested comb held in retest for another round.
    return pairing

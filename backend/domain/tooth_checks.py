from core.errors import DomainError
from domain import loans, stock, strokes


def verify(conn, stroke_id, body, actor):
    stroke = strokes.find(conn, stroke_id)
    loan = loans.find(conn, stroke["loan_id"])
    comb = stock.comb(conn, loan["comb_code"], lock=True)
    if loan["attendant"] == actor:
        raise DomainError(409, "The issuing attendant cannot sign the tooth check")
    if comb["state"] != "held" or stroke["state"] != "flagged":
        raise DomainError(409, "A tooth check requires a flag on an actively held comb")
    latest = conn.execute(
        "SELECT id FROM workshop_strokes WHERE loan_id=%s ORDER BY ordinal DESC LIMIT 1", (loan["id"],),
    ).fetchone()
    if latest["id"] != stroke_id or body.tooth_number > comb["teeth"]:
        raise DomainError(409, "Review must address a real tooth for the latest flagged stroke")
    if stroke["ordinal"] >= 6 and body.finding == "debris_cleared":
        raise DomainError(409, "Diagnostic allowance used up. Retire the comb after confirming deformation")
    record = conn.execute(
        "INSERT INTO tooth_reviews(stroke_id,verifier,tooth_number,finding,note) "
        "VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (stroke_id, actor, body.tooth_number, body.finding, body.note),
    ).fetchone()
    retired = body.finding == "tooth_deformed"
    stock.set_state(conn, comb["code"], "retired" if retired else "retest")
    if retired:
        conn.execute("UPDATE teaching_loans SET state='sent_to_retire',closed_at=now() WHERE id=%s", (loan["id"],))
    return record

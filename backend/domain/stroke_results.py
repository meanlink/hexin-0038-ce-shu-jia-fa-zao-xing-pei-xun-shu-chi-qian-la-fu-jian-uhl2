from core.errors import DomainError
from domain import loans, robust_model, stock


def run_for_loan(conn, loan_id):
    loan = loans.find(conn, loan_id)
    comb = stock.comb(conn, loan["comb_code"], lock=True)
    row = conn.execute(
        "SELECT * FROM workshop_strokes WHERE loan_id=%s AND state='queued' ORDER BY ordinal LIMIT 1",
        (loan_id,),
    ).fetchone()
    if row is None or comb["state"] not in {"loaned", "retest"}:
        raise DomainError(409, "The queued stroke lost its workshop context")
    try:
        result = robust_model.score(row["model_rows"], row["force_newtons"])
    except robust_model.NarrowReference as error:
        conn.execute("UPDATE workshop_strokes SET state='blocked' WHERE id=%s", (row["id"],))
        return {"stroke_id": row["id"], "state": "blocked", "reason": str(error)}
    nominal = result["distance_squared"] <= result["limit"]
    state = "nominal" if nominal else "flagged"
    conn.execute(
        "UPDATE workshop_strokes SET state=%s,distance_squared=%s,distance_limit=%s,feature_digest=%s WHERE id=%s",
        (state, result["distance_squared"], result["limit"], result["reference_hash"], row["id"]),
    )
    stock.set_state(conn, comb["code"], "returnable" if nominal else "held")
    return {"stroke_id": row["id"], "state": state, "training_count": len(row["model_rows"]), **result}

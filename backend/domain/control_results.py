from core.errors import DomainError
from domain import control_pairings, robust_model


def run_for_pairing(conn, pairing_id, role):
    pairing = control_pairings.find(conn, pairing_id)
    if pairing["state"] != "open":
        raise DomainError(409, "This control pairing is already judged")
    row = conn.execute(
        "SELECT * FROM control_strokes WHERE pairing_id=%s AND role=%s FOR UPDATE",
        (pairing_id, role),
    ).fetchone()
    if row is None or row["state"] != "queued":
        raise DomainError(409, "The queued control curve is missing")
    try:
        # Both curves score against the same frozen reference snapshot captured at registration.
        result = robust_model.score(pairing["reference_rows"], row["force_newtons"])
    except robust_model.NarrowReference as error:
        conn.execute("UPDATE control_strokes SET state='blocked' WHERE id=%s", (row["id"],))
        return {"control_stroke_id": row["id"], "state": "blocked", "reason": str(error)}
    nominal = result["distance_squared"] <= result["limit"]
    state = "nominal" if nominal else "flagged"
    conn.execute(
        "UPDATE control_strokes SET state=%s,distance_squared=%s,distance_limit=%s,feature_digest=%s "
        "WHERE id=%s",
        (state, result["distance_squared"], result["limit"], result["reference_hash"], row["id"]),
    )
    # Judgement waits until both curves are in; the control comb is released here.
    pairing = control_pairings.finalize(conn, pairing_id)
    return {
        "control_stroke_id": row["id"],
        "state": state,
        "pairing_state": pairing["state"],
        "training_count": len(pairing["reference_rows"]),
        **result,
    }

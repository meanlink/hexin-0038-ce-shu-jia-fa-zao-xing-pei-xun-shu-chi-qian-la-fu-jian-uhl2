from core.errors import DomainError
from domain import loans, stock


def detail(conn, loan_id):
    loan = loans.find(conn, loan_id)
    comb = stock.comb(conn, loan["comb_code"])
    traces = conn.execute(
        "SELECT s.id,s.ordinal,s.fiber_code,s.state,s.force_newtons,s.job_id,s.distance_squared,s.distance_limit,"
        "s.feature_digest,r.finding,r.tooth_number,r.verifier "
        "FROM workshop_strokes s LEFT JOIN tooth_reviews r ON r.stroke_id=s.id "
        "WHERE s.loan_id=%s ORDER BY s.ordinal", (loan_id,),
    ).fetchall()
    return {
        "loan": loan,
        "state_on_rack": comb["state"],
        "traces": traces,
        "control_pairings": _pairing_rows(conn, loan_id),
    }


def _pairing_rows(conn, loan_id):
    return conn.execute(
        "SELECT id,control_comb_code,test_fiber_code,control_fiber_code,state,created_at,closed_at "
        "FROM control_pairings WHERE loan_id=%s ORDER BY id", (loan_id,),
    ).fetchall()


def pairings(conn, loan_id):
    loans.find(conn, loan_id)
    rows = _pairing_rows(conn, loan_id)
    return [_with_strokes(conn, row) for row in rows]


def pairing_detail(conn, pairing_id):
    row = conn.execute("SELECT * FROM control_pairings WHERE id=%s", (pairing_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Control pairing not found")
    return _with_strokes(conn, row)


def _with_strokes(conn, pairing):
    curves = conn.execute(
        "SELECT role,fiber_code,state,job_id,distance_squared,distance_limit,feature_digest "
        "FROM control_strokes WHERE pairing_id=%s ORDER BY role", (pairing["id"],),
    ).fetchall()
    return {**pairing, "curves": curves}

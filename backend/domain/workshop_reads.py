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
    return {"loan": loan, "state_on_rack": comb["state"], "traces": traces}

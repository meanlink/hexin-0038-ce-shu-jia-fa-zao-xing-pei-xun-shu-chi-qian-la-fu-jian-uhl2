from core.errors import DomainError
from domain import stock


def find(conn, loan_id):
    row = conn.execute("SELECT * FROM teaching_loans WHERE id=%s", (loan_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Workshop loan not found")
    return row


def open_loan(conn, body, user):
    comb = stock.comb(conn, body.comb_code, lock=True)
    stock.fiber(conn, body.fiber_code)
    if comb["state"] != "rack":
        raise DomainError(409, "Comb is not available on the tool rack")
    loan = conn.execute(
        "INSERT INTO teaching_loans(comb_code,initial_fiber,attendant) VALUES (%s,%s,%s) RETURNING *",
        (comb["code"], body.fiber_code, user),
    ).fetchone()
    stock.set_state(conn, comb["code"], "loaned")
    return loan


def close(conn, loan_id, user):
    loan = find(conn, loan_id)
    tool = stock.comb(conn, loan["comb_code"], lock=True)
    if loan["attendant"] != user or find(conn, loan_id)["state"] != "active" or tool["state"] != "returnable":
        raise DomainError(409, "The attendant must pass the force screen before returning this comb")
    stock.set_state(conn, tool["code"], "rack")
    return conn.execute(
        "UPDATE teaching_loans SET state='closed',closed_at=now() WHERE id=%s RETURNING *", (loan_id,),
    ).fetchone()

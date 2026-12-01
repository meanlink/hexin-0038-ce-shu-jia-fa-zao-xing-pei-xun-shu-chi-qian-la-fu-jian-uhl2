from core.errors import DomainError


def comb(conn, code, *, lock=False):
    query = "SELECT * FROM teaching_combs WHERE code=%s" + (" FOR UPDATE" if lock else "")
    row = conn.execute(query, (code,)).fetchone()
    if row is None:
        raise DomainError(404, "Training comb not found")
    return row


def fiber(conn, code):
    row = conn.execute("SELECT * FROM fiber_locks WHERE code=%s", (code,)).fetchone()
    if row is None:
        raise DomainError(404, "Synthetic practice lock not found")
    return row


def add_comb(conn, body):
    return conn.execute(
        "INSERT INTO teaching_combs(code,alias,teeth,profile) "
        "VALUES (%(code)s,%(alias)s,%(teeth)s,%(profile)s) RETURNING *", body.model_dump(),
    ).fetchone()


def add_fiber(conn, body):
    return conn.execute(
        "INSERT INTO fiber_locks(code,lot,fiber_type,nominal_length_mm) "
        "VALUES (%(code)s,%(lot)s,%(fiber_type)s,%(nominal_length_mm)s) RETURNING *", body.model_dump(),
    ).fetchone()


def set_state(conn, code, state):
    conn.execute("UPDATE teaching_combs SET state=%s WHERE code=%s", (state, code))

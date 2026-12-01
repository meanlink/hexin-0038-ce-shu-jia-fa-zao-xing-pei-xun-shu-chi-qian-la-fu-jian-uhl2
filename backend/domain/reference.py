from core.errors import DomainError


def register(conn, body):
    return conn.execute(
        "INSERT INTO force_reference(code,profile,fiber_type,force_newtons) "
        "VALUES (%(code)s,%(profile)s,%(fiber_type)s,%(force_newtons)s) RETURNING *",
        body.model_dump(),
    ).fetchone()


def cohort(conn, profile, fiber_type):
    rows = conn.execute(
        "SELECT code,force_newtons FROM force_reference WHERE profile=%s AND fiber_type=%s "
        "ORDER BY code LIMIT 300", (profile, fiber_type),
    ).fetchall()
    if len(rows) < 24:
        raise DomainError(409, "At least 24 nominal traces are needed for this comb and fiber pairing")
    return rows


def summary(conn):
    return conn.execute(
        "SELECT profile,fiber_type,count(*) AS nominal_samples FROM force_reference "
        "GROUP BY profile,fiber_type ORDER BY profile,fiber_type",
    ).fetchall()

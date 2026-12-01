from random import Random


def seed(conn):
    conn.execute(
        "INSERT INTO teaching_combs(code,alias,teeth,profile) VALUES "
        "('C-16','宽齿教学梳',16,'wide'),"
        "('C-17','宽齿对照梳',16,'wide') ON CONFLICT DO NOTHING"
    )
    for code, lot in (
        ("SYN-A11", "LOT-A"), ("SYN-A12", "LOT-A"),
        ("SYN-B20", "LOT-B"), ("SYN-B21", "LOT-B"),
        ("SYN-C30", "LOT-C"), ("SYN-C31", "LOT-C"),
    ):
        conn.execute(
            "INSERT INTO fiber_locks(code,lot,fiber_type,nominal_length_mm) "
            "VALUES (%s,%s,'straight',235) ON CONFLICT DO NOTHING", (code, lot),
        )
    random = Random(38)
    for index in range(42):
        base = 2.7 + random.uniform(-0.25, 0.25)
        spike = 0.3 + random.uniform(-0.15, 0.15)
        drag = 0.28 + random.uniform(-0.1, 0.1)
        trace = [0.2, base, base + 0.03, base - 0.12, base + 0.09, base + spike, drag + 0.015, drag - 0.015]
        conn.execute(
            "INSERT INTO force_reference(code,profile,fiber_type,force_newtons) "
            "VALUES (%s,'wide','straight',%s) ON CONFLICT DO NOTHING",
            (f"REF-{index:02}", trace),
        )

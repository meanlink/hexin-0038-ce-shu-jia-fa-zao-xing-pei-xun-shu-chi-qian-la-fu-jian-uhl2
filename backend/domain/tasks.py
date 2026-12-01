from core.errors import DomainError
from domain.control_results import run_for_pairing
from domain.stroke_results import run_for_loan


def run(conn, kind, payload):
    if kind == "score-stroke":
        return run_for_loan(conn, payload["loan_id"])
    if kind == "score-control":
        return run_for_pairing(conn, payload["pairing_id"], payload["role"])
    raise DomainError(400, "Unsupported comb workshop job")

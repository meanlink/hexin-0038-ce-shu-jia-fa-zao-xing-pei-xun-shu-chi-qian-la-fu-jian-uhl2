from core.errors import DomainError
from domain.stroke_results import run_for_loan


def run(conn, kind, payload):
    if kind != "score-stroke":
        raise DomainError(400, "Unsupported comb workshop job")
    return run_for_loan(conn, payload["loan_id"])

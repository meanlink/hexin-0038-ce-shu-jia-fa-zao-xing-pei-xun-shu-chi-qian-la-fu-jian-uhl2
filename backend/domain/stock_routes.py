from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import reference, stock
from domain.contracts import Code, CombEntry, FiberEntry, ReferenceEntry

router = APIRouter(tags=["Comb and synthetic fibers"])


@router.get("/combs/{code}")
def comb(code: Code, _user=Depends(allow())):
    with transaction() as conn:
        return stock.comb(conn, code)


@router.post("/combs", status_code=201)
def add_comb(body: CombEntry, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return stock.add_comb(conn, body)


@router.post("/fiber-locks", status_code=201)
def add_fiber(body: FiberEntry, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return stock.add_fiber(conn, body)


@router.get("/force-reference")
def info(_user=Depends(allow())):
    with transaction() as conn:
        return {"cohorts": reference.summary(conn)}


@router.post("/force-reference", status_code=201)
def new_reference(body: ReferenceEntry, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return reference.register(conn, body)

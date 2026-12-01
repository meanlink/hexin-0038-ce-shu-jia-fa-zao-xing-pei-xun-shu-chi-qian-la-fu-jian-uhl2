from fastapi import APIRouter

from domain.stock_routes import router as stock
from domain.workshop_routes import router as workshop

router = APIRouter()
router.include_router(stock)
router.include_router(workshop)

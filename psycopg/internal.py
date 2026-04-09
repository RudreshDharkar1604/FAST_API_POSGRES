
from fastapi import APIRouter
from api.internal import info_diario



modulo_core = APIRouter(
    prefix="/api",
    tags=["Internal"],
    # description="API para funcionalidades comunes y utilidades"
)

modulo_core.include_router(prefix="/info-diario", tags=["Internal"], router=info_diario.router)
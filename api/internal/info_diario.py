from fastapi import APIRouter, Depends
from core.database import get_db
from models import ErrorResponses
from psycopg.informe_diaro import obtener_tipo_de_informe       

router = APIRouter(tags=["Info Diario"])

@router.get("/tipo-de-informe", response_model=list[dict])
async def listar_tipo_de_informe(db=Depends(get_db)):
    try:
        result = obtener_tipo_de_informe(db)    
        return result
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
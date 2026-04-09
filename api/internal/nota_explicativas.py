from fastapi import APIRouter, Depends
from core.database import get_db
from typing import Union
from models.ErrorResponses import ErrorResponses
from models.nota_explicativas_request import NotaExplicativasRequest
from psycopg.nota_explicativas import crear_nota_explicativas, validar_nota_explicativa_detalle_recordar, validar_cuenta_contable_para_fecha_informe, validar_orden_para_fecha_informe, validar_cuenta_contable_para_fecha_informe       

router = APIRouter(tags=["Nota Explicativas"])

@router.post("/", response_model=Union[dict, ErrorResponses], responses={
    200: {"model": dict},
    400: {"model": ErrorResponses}, 
    500: {"model": ErrorResponses}
})
async def crear_nota_explicativa(request:NotaExplicativasRequest,db=Depends(get_db)):
    try:
        # Validar que no haya registros duplicados en el detalle (cuenta contable u orden)
        if validar_nota_explicativa_detalle_recordar(request.detalle):
            return ErrorResponses(
                Codigo=400,
                Errores=[f"El detalle de la nota explicativa tiene registros duplicados en cuenta contable u orden"]
            )
        # validate feca_informe from obtenar_ultima_fecha_operativa() from cierra psycopg module
        


        # Validar cada detalle
        for item in request.detalle:
            if await validar_cuenta_contable_para_fecha_informe(request.fecha_informe, item.cuenta_contable, db):
                return ErrorResponses(
                    Codigo=400,
                    Errores=[f"La cuenta contable '{item.cuenta_contable}' no es válida para la fecha de informe {request.fecha_informe}"]
                )
            if await validar_orden_para_fecha_informe(request.fecha_informe, item.orden, db):
                return ErrorResponses(
                    Codigo=400,
                    Errores=[f"El orden '{item.orden}' ya existe para la fecha de informe {request.fecha_informe}"]
                )
        
        # Si todas las validaciones pasan, crear la nota explicativa
        resulado = await crear_nota_explicativas(fecha_informe=request.fecha_informe,detalles=request.detalle,db=db)
        print(f"Resultado de creación de nota explicativa: {resulado}")
        return {"result": resulado, "message": "Nota explicativa creada exitosamente"}
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
from core.database import AsyncDatabase, AsyncSessionLocal
from datetime import date
import json
from models import ErrorResponses
from models.nota_explicativas_request import NotaExplicativasDetalleItem

    

async def validar_cuenta_contable_para_fecha_informe(fecha_informe:date, cuenta_contable:str, db:AsyncDatabase):
    sql = f"""
        SELECT 1
        FROM contabilidad.nota_n3 n3 
        JOIN contabilidad.nota_n3_detalle n3d 
            ON n3.nota_n3_id = n3d.nota_n3_id
        WHERE n3.fecha_informe = '{fecha_informe}'
          AND n3d.cuenta_contable = '{cuenta_contable}'
    """
    result = await db.execute(sql)
    print(f"Result for cuenta_contable '{cuenta_contable}': {result}")
    return result

async def validar_orden_para_fecha_informe(fecha_informe:date, orden:int, db:AsyncDatabase):
    sql = f"""
        SELECT 1
        FROM contabilidad.nota_n3 n3 
        JOIN contabilidad.nota_n3_detalle n3d 
            ON n3.nota_n3_id = n3d.nota_n3_id
        WHERE n3d.orden = {orden}
          AND n3.fecha_informe = '{fecha_informe}'
        LIMIT 1
    """
    result = await db.execute(sql)
    print(f"Result for orden '{orden}': {result}")
    return result

def validar_nota_explicativa_detalle_recordar(detalle:list[NotaExplicativasDetalleItem]):
    orden_set = set()
    cuenta_set = set()

    for item in detalle:
        if item.orden in orden_set:
            print(f"Orden duplicado: {item.orden}")
            raise Exception(
                Codigo=400,
                Errores=[f"Orden duplicado: {item.orden}"]
            )

        if item.cuenta_contable in cuenta_set:
            print(f"Cuenta contable duplicada: {item.cuenta_contable}")
            raise Exception(
                Codigo=400,
                Errores=[f"Cuenta contable duplicada: {item.cuenta_contable}"]
            )

        orden_set.add(item.orden)
        cuenta_set.add(item.cuenta_contable)

    return False


async def crear_nota_explicativas(fecha_informe,detalles,db):
    query = """
        CALL contabilidad.sp_insertar_nota_n3_con_detalles(
            :fecha_informe,
            :usuario,
            :detalle
        )
    """

    params = {
        "fecha_informe": fecha_informe,
        "usuario": "abc",
        "detalle": json.dumps([item.model_dump() for item in detalles])
    }

    return await db.execute(query, params)
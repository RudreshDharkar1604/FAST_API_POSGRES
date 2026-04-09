
from pydantic import BaseModel
from datetime import date


class NotaExplicativasDetalleItem(BaseModel):
    orden:int
    cuenta_contable:str
    comentario:str

class NotaExplicativasRequest(BaseModel):
    fecha_informe:date
    detalle:list[NotaExplicativasDetalleItem]

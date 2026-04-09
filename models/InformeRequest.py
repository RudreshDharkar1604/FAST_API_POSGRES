from pydantic import BaseModel
from datetime import date 

class InformeRequest(BaseModel):
    fecha_operacion:date
    
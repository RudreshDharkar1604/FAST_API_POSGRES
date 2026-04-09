# { 

#     "Codigo": 99999, 

#     "Errores": [ 

#         "Descriptive Error Text", 

#         "Descriptive Error Text" 

#     ] 
from pydantic import BaseModel
from typing import Optional

class ErrorResponses(BaseModel):
    Codigo: int
    Errores: Optional[list[str]] = None

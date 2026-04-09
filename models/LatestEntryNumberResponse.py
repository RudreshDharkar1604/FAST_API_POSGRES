
from pydantic import BaseModel
from typing import  Optional

class LatestEntryNumberResponse(BaseModel):
    entry_number: int
    
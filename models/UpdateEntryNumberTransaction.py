from pydantic import BaseModel
from typing import Optional

class UpdateTransaction(BaseModel):
    id_transaction: int
    entry_number: int
    transaction_date:str
    transaction_type:Optional[str] = None
    concept:str
    reference:str
    currency_code:str
    exchange_rate:float
    movement_type:str
    status:int
    total_debit:float
    total_credit:float
    created_by:int
    

    
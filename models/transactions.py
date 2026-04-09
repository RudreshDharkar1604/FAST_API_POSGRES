
from datetime import date

from pydantic import BaseModel

from typing import Optional

class NewTransactionRequest(BaseModel):
    entry_number: Optional[int] = None
    transaction_date:date
    transactionType:Optional[str] = None
    concept:str
    reference:str
    currency_code:str
    exchange_rate:float
    movement_type:str
    status:Optional[int] = None
    totalDebits:float
    totalCredits:float
    created_by:Optional[int] = None
    transactions: Optional[list[dict]] = None

class UpdateTransactionRequest(BaseModel):
    id_transaction:int
    entry_number: Optional[int] = None
    transaction_date: Optional[date] = None
    transactionType: Optional[str] = None
    concept: Optional[str] = None
    reference: Optional[str] = None
    currency_code: Optional[str] = None
    exchange_rate: Optional[float] = None
    movement_type: Optional[str] = None
    status: Optional[int] = None
    totalDebits: Optional[float] = None
    totalCredits: Optional[float] = None
    created_by: Optional[int] = None
    transactions: Optional[list[dict]] = None
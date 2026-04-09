from fastapi import APIRouter,Depends
from core.database import get_db
from models.transactions import NewTransactionRequest, UpdateTransactionRequest
from services.accounting import create_full_transaction, get_all_auxillary_accounts, get_all_transactions, get_entry_number, get_transaction_by_id, update_entry_number_transaction, update_transaction_by_id
from models.ErrorResponses import ErrorResponses
from models.LatestEntryNumberResponse import LatestEntryNumberResponse

router = APIRouter(prefix="/accounting", tags=["Accounting"])

@router.get("/auxiliary-accounts/{account_code}", response_model=list[dict] | ErrorResponses)
async def fetch_auxiliary_accounts(account_code:str,db = Depends(get_db)):
    """
    Fetch all active auxiliary accounts from the chart of accounts which has 
    the specified account code .
    """
    print(f"Fetching auxiliary accounts for account code: {account_code}")
    try:
        result = await get_all_auxillary_accounts(account_code=account_code, db=db)
        return result
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
    
@router.get(
    "/entry-number",
    response_model=LatestEntryNumberResponse | ErrorResponses
)
async def fetch_latest_entry_number(db=Depends(get_db)):                
    """
    Fetch the latest entry number.
    """
    print("Fetching latest entry number")
    try:
        result = await get_entry_number(db=db)
        print(f"Latest entry number fetched: {result['entry_number']} and result is {result}")
        if not result.get('id_transaction'):
            return LatestEntryNumberResponse(entry_number=result['entry_number'])
        return LatestEntryNumberResponse(entry_number=result['entry_number'],id_transaction=result['id_transaction'])
    
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )   
    

@router.get("/all-transactions")
async def fetch_all_transactions(db=Depends(get_db)):
    """
    Fetch all transactions.
    """
    print("Fetching all transactions")
    try:
        result = await get_all_transactions(db=db)
        return result
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
    

@router.post("/create-transaction")
async def create_transaction(transaction_data: NewTransactionRequest, db=Depends(get_db)):
    """
    Create a new transaction.
    """
    print("Creating new transaction")
    try:
        result = await create_full_transaction(db=db, transaction_data=transaction_data)
        return result
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
    

@router.get("/transactions/{id_transaction}")
async def get_transaction_by_id_router(id_transaction: int, db=Depends(get_db)):
    """
    Fetch a transaction by its ID.
    """
    print(f"Fetching transaction with ID: {id_transaction}")
    try:
        result = await get_transaction_by_id(transaction_id=id_transaction, db=db)
        return result
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
    

@router.put("/update-transaction/{id_transaction}")
async def update_transaction_by_id_router(id_transaction: int, update_data: UpdateTransactionRequest):
    """
    Update the entry number of a transaction.
    """
    print(f"Updating entry number for transaction ID: {id_transaction}")
    try:
        await update_transaction_by_id(id_transaction=id_transaction, transaction_data=update_data)
        return {"message": f"Entry number updated for transaction ID {id_transaction}"}
    except Exception as e:
        return ErrorResponses(
            Codigo=99999,
            Errores=[str(e)]
        )
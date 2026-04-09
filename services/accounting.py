
from datetime import date
from core.database import AsyncDatabase, AsyncSessionLocal
from decimal import Decimal
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text
from models.transactions import NewTransactionRequest, UpdateTransactionRequest
from models.LatestEntryNumberResponse import LatestEntryNumberResponse


async def get_all_auxillary_accounts(account_code: str, db: AsyncDatabase):
   
    query = """
        SELECT *
        FROM public.chart_of_accounts
        WHERE is_auxiliary = TRUE
        AND is_active = TRUE
        AND account_code ILIKE :account_code || '%'
        ORDER BY id_account ASC
    """

    result = await db.fetch_all(
        query,
        {"account_code": account_code}
    )
    if not result:
        # return {
        #     "Codigo": 99999,
        #     "Mensaje": "NO RECORDS EXIST FOR THE GIVEN CRITERIA",
        #     "Id": 0
        # }
        return []

    return result
    
async def get_entry_number(db: AsyncDatabase):
    query = """
        SELECT entry_number
        FROM public.transactions
        ORDER BY entry_number DESC
        LIMIT 1
    """
    result = await db.fetch_one(query)

    if result is None:
        new_entry_number = 1
    else:
        new_entry_number = result["entry_number"] + 1

    return {"entry_number": new_entry_number}

async def update_entry_number_transaction(entry_number:int , id_transaction:int, db: AsyncDatabase):
    query = """
        UPDATE public.transactions
        SET entry_number = :entry_number
        WHERE id_transaction = :id_transaction
    """
    await db.execute(
        query,
        {"entry_number": entry_number, "id_transaction": id_transaction}
    )



async def get_all_transactions(db: AsyncDatabase):
    query = """
        SELECT id_transaction,entry_number,reference,concept,
        transaction_date,currency_code,movement_type,
        exchange_rate,total_debit,total_credit FROM public.transactions
        ORDER BY id_transaction ASC 
    """
    result = await db.fetch_all(query)
    for row in result:
        row["amount"] = row["total_credit"] + row["total_debit"]
    if not result:
        return []
    
    return result


import logging



logger = logging.getLogger("transaction_logger")

async def create_full_transaction(
    db: AsyncDatabase,
    transaction_data: NewTransactionRequest
):
    async with AsyncSessionLocal() as session:
        async with session.begin():

            data = transaction_data.dict()

            # Validate balance
            total_debit = sum(
                Decimal(str(d["amount"]))
                for d in data["transactions"]
                if d["origin"] == "D"
            )

            total_credit = sum(
                Decimal(str(d["amount"]))
                for d in data["transactions"]
                if d["origin"] == "C"
            )

            if total_debit != total_credit:
                raise ValueError("Transaction not balanced")
            
            res = await get_entry_number(db=db)
            entry_number = res["entry_number"]

            #  Insert Header RETURNING id
            result = await session.execute(text("""
                INSERT INTO public.transactions (
                    entry_number,
                    transaction_date,
                    concept,
                    reference,
                    currency_code,
                    exchange_rate,
                    movement_type,
                    created_by,
                    status,
                    total_debit,
                    total_credit
                )
                VALUES (
                    :entry_number,
                    :transaction_date,
                    :concept,
                    :reference,
                    :currency_code,
                    :exchange_rate,
                    :movement_type,
                    :created_by,
                    :status,
                    :total_debit,
                    :total_credit
                )
                RETURNING id_transaction
            """), {
                "entry_number": entry_number,  
                "transaction_date": data["transaction_date"],
                "concept": data["concept"],
                "reference": data["reference"],
                "currency_code": data["currency_code"],
                "exchange_rate": data["exchange_rate"],
                "movement_type": data["movement_type"],
                "created_by": 1,
                "status": 1,
                "total_debit": total_debit,
                "total_credit": total_credit
            })

            transaction_id = result.scalar_one()

            #  Process Details
            for detail in data["transactions"]:

                amount = Decimal(str(detail["amount"]))
                origin = detail["origin"]
                account_code = detail["accountCode"]

                debit = amount if origin == "D" else Decimal("0")
                credit = amount if origin == "C" else Decimal("0")

                # Get account in SAME session
                acc = await session.execute(text("""
                    SELECT id_account
                    FROM public.chart_of_accounts
                    WHERE account_code = :code
                    AND is_auxiliary = TRUE
                """), {"code": account_code})

                acc_row = acc.fetchone()
                if not acc_row:
                    raise ValueError("Invalid auxiliary account")

                id_account = acc_row.id_account

                # Insert detail
                await session.execute(text("""
                    INSERT INTO public.transaction_details (
                        id_transaction,
                        id_account,
                        debit,
                        credit
                    )
                    VALUES (
                        :tid,
                        :id_account,
                        :debit,
                        :credit
                    )
                """), {
                    "tid": transaction_id,
                    "id_account": id_account,
                    "debit": debit,
                    "credit": credit
                })

                # Update balance
                await session.execute(text("""
                    INSERT INTO public.account_balances (
                        id_account,
                        balance_date,
                        total_debits,
                        total_credits,
                        balance
                    )
                    VALUES (
                        :id_account,
                        :date,
                        :debit,
                        :credit,
                        0
                    )
                    ON CONFLICT (id_account, balance_date)
                    DO UPDATE SET
                        total_debits = account_balances.total_debits + EXCLUDED.total_debits,
                        total_credits = account_balances.total_credits + EXCLUDED.total_credits,
                        balance =
                            (account_balances.total_debits + EXCLUDED.total_debits)
                            -
                            (account_balances.total_credits + EXCLUDED.total_credits)
                """), {
                    "id_account": id_account,
                    "date": data["transaction_date"],
                    "debit": debit,
                    "credit": credit
                })

        return {"message": "Transaction created successfully"}
    

async def get_transaction_by_id(transaction_id: int, db: AsyncDatabase):
    query = """
        SELECT 
            t.id_transaction,
            t.entry_number,
            t.transaction_date,
            t.movement_type,
            t.concept,
            t.reference,
            t.currency_code,
            t.exchange_rate,

            t.created_by,
            t.status,
            t.total_debit,
            t.total_credit,

            td.id_detail,
            td.id_account,
            td.debit,
            td.credit,
            a.account_code,
            a.account_name,
            a.account_type

        FROM public.transactions t
        JOIN public.transaction_details td 
            ON t.id_transaction = td.id_transaction
        JOIN public.chart_of_accounts a 
            ON td.id_account = a.id_account

        WHERE t.id_transaction = :transaction_id;
    """
    rows = await db.fetch_all(query,{"transaction_id": transaction_id})

    if not rows:
        return None

    transaction = {
        "id_transaction": rows[0]["id_transaction"],
        "entry_number": rows[0]["entry_number"],
        "transaction_date": rows[0]["transaction_date"],
        "concept": rows[0]["concept"],
        "reference": rows[0]["reference"],
        "currency_code": rows[0]["currency_code"],
        "exchange_rate": rows[0]["exchange_rate"],
        "movement_type": rows[0]["movement_type"],
        "created_by": rows[0]["created_by"],
        "status": rows[0]["status"],
        "total_debit": rows[0]["total_debit"],
        "total_credit": rows[0]["total_credit"],
        "transactions": []
    }

    for row in rows:
        origin = "D" if row["debit"] > 0 else "C"
        amount = row["debit"] if origin == "D" else row["credit"]
        transaction["transactions"].append({
            "id_account": row["id_account"],
            "id_detail": row["id_detail"],
            "accountCode": row["account_code"],
            "description": row["account_name"],
            "debit": row["debit"],
            "credit": row["credit"],
            "origin": origin,
            "amount": amount
        })

    return transaction




# async def update_transaction_by_id(
#     id_transaction: int,
#     transaction_data:UpdateTransactionRequest
# ):
#     try:
#         async with AsyncSessionLocal() as session:
#             async with session.begin():

#                 data = transaction_data.dict()
#                 print(f"Updating transaction ID: {id_transaction} with data: {data}")
#                 # ==============================
#                 # VALIDATE BALANCE
#                 # ==============================
#                 total_debit = sum(
#                     Decimal(str(d["amount"]))
#                     for d in data["transactions"]
#                     if d["origin"] == "D"
#                 )

#                 total_credit = sum(
#                     Decimal(str(d["amount"]))
#                     for d in data["transactions"]
#                     if d["origin"] == "C"
#                 )

#                 if total_debit != total_credit:
#                     raise ValueError("Transaction not balanced")

#                 # ==============================
#                 # UPDATE HEADER
#                 # ==============================
#                 await session.execute(
#                     text("""
#                         UPDATE public.transactions
#                         SET
#                             concept = :concept,
#                             reference = :reference,
#                             currency_code = :currency_code,
#                             exchange_rate = :exchange_rate,
#                             movement_type = :movement_type,
#                             total_debit = :total_debit,
#                             total_credit = :total_credit
#                         WHERE id_transaction = :id_transaction
#                     """),
#                     {
#                         "concept": data["concept"],
#                         "reference": data["reference"],
#                         "currency_code": data["currency_code"],
#                         "exchange_rate": data["exchange_rate"],
#                         "movement_type": data["movement_type"],
#                         "total_debit": total_debit,
#                         "total_credit": total_credit,
#                         "id_transaction": id_transaction,
#                     }
#                 )

#                 # ==============================
#                 # PROCESS DETAILS
#                 # ==============================
#                 for detail in data["transactions"]:

#                     amount = Decimal(str(detail["amount"]))
#                     origin = detail["origin"]
#                     account_code = detail["accountCode"]

#                     debit = amount if origin == "D" else Decimal("0")
#                     credit = amount if origin == "C" else Decimal("0")
#                     new_effect = debit - credit

#                     # Get account id
#                     result = await session.execute(
#                         text("""
#                             SELECT id_account
#                             FROM public.chart_of_accounts
#                             WHERE account_code = :code
#                             AND is_auxiliary = TRUE
#                         """),
#                         {"code": account_code}
#                     )
#                     acc = result.fetchone()

#                     if not acc:
#                         raise ValueError("Invalid auxiliary account")

#                     id_account = acc[0]
#                     print(f"Detail ID: {detail.get('id_detail')}")
#                     # ==============================
#                     # EXISTING DETAIL
#                     # ==============================
#                     if detail.get("id_detail"):

#                         result = await session.execute(
#                             text("""
#                                 SELECT id_account, debit, credit
#                                 FROM public.transaction_details
#                                 WHERE id_detail = :id_detail
#                             """),
#                             {"id_detail": detail["id_detail"]}
#                         )
#                         old_detail = result.fetchone()

#                         if not old_detail:
#                             raise ValueError("Detail not found")

#                         old_id_account = old_detail[0]
#                         old_debit = Decimal(str(old_detail[1]))
#                         old_credit = Decimal(str(old_detail[2]))
#                         old_effect = old_debit - old_credit

#                         await session.execute(
#                             text("""
#                                 UPDATE public.transaction_details
#                                 SET
#                                     id_account = :id_account,
#                                     debit = :debit,
#                                     credit = :credit
#                                 WHERE id_detail = :id_detail
#                             """),
#                             {
#                                 "id_detail": detail["id_detail"],
#                                 "id_account": id_account,
#                                 "debit": debit,
#                                 "credit": credit
#                             }
#                         )

#                         if old_id_account != id_account:

#                             await session.execute(
#                                 text("""
#                                     UPDATE public.account_balances
#                                     SET balance = balance - :old_effect
#                                     WHERE id_account = :old_id
#                                 """),
#                                 {
#                                     "old_effect": old_effect,
#                                     "old_id": old_id_account
#                                 }
#                             )

#                             await session.execute(
#                                 text("""
#                                     UPDATE public.account_balances
#                                     SET balance = balance + :new_effect
#                                     WHERE id_account = :new_id
#                                 """),
#                                 {
#                                     "new_effect": new_effect,
#                                     "new_id": id_account
#                                 }
#                             )

#                         else:
#                             difference = new_effect - old_effect

#                             await session.execute(
#                                 text("""
#                                     UPDATE public.account_balances
#                                     SET balance = balance + :difference
#                                     WHERE id_account = :id_account
#                                 """),
#                                 {
#                                     "difference": difference,
#                                     "id_account": id_account
#                                 }
#                             )

#                     # ==============================
#                     # NEW DETAIL
#                     # ==============================
#                     else:
                        
#                         await session.execute(
#                             text("""
#                                 INSERT INTO public.transaction_details (
#                                     id_transaction,
#                                     id_account,
#                                     debit,
#                                     credit
#                                 )
#                                 VALUES (
#                                     :id_transaction,
#                                     :id_account,
#                                     :debit,
#                                     :credit
#                                 )
#                             """),
#                             {
#                                 "id_transaction": id_transaction,
#                                 "id_account": id_account,
#                                 "debit": debit,
#                                 "credit": credit
#                             }
#                         )

#                         await session.execute(
#                             text("""
#                                 UPDATE public.account_balances
#                                 SET balance = balance + :new_effect
#                                 WHERE id_account = :id_account
#                             """),
#                             {
#                                 "new_effect": new_effect,
#                                 "id_account": id_account
#                             }
#                         )

#         return {"message": "Transaction updated successfully"}

#     except Exception as e:
#         logger.exception("Error updating transaction")
#         raise e







async def update_transaction_by_id(
    id_transaction: int,
    transaction_data
):
    try:
        async with AsyncSessionLocal() as session:
            async with session.begin():  

                data = transaction_data.dict()

                # =====================================
                # 1️⃣ VALIDATE BALANCE
                # =====================================
                total_debit = sum(
                    Decimal(str(d["amount"]))
                    for d in data["transactions"]
                    if d["origin"] == "D"
                )

                total_credit = sum(
                    Decimal(str(d["amount"]))
                    for d in data["transactions"]
                    if d["origin"] == "C"
                )

                if total_debit != total_credit:
                    raise ValueError("Transaction not balanced")

                # =====================================
                # 2️⃣ UPDATE HEADER
                # =====================================
                await session.execute(
                    text("""
                        UPDATE public.transactions
                        SET
                            concept = :concept,
                            reference = :reference,
                            currency_code = :currency_code,
                            exchange_rate = :exchange_rate,
                            movement_type = :movement_type,
                            total_debit = :total_debit,
                            total_credit = :total_credit
                        WHERE id_transaction = :id_transaction
                    """),
                    {
                        "concept": data["concept"],
                        "reference": data["reference"],
                        "currency_code": data["currency_code"],
                        "exchange_rate": data["exchange_rate"],
                        "movement_type": data["movement_type"],
                        "total_debit": total_debit,
                        "total_credit": total_credit,
                        "id_transaction": id_transaction,
                    }
                )

                # =====================================
                # 3️⃣ HANDLE DELETED DETAILS
                # =====================================

                # Get all existing DB details
                result = await session.execute(
                    text("""
                        SELECT id_detail, id_account, debit, credit
                        FROM public.transaction_details
                        WHERE id_transaction = :id_transaction
                    """),
                    {"id_transaction": id_transaction}
                )

                existing_details = result.fetchall()

                # Collect IDs from frontend
                frontend_ids = {
                    d["id_detail"]
                    for d in data["transactions"]
                    if d.get("id_detail")
                }

                # Detect deleted rows
                for row in existing_details:

                    db_id_detail = row[0]
                    db_id_account = row[1]
                    db_debit = Decimal(str(row[2]))
                    db_credit = Decimal(str(row[3]))
                    db_effect = db_debit - db_credit

                    if db_id_detail not in frontend_ids:

                        # Reverse balance
                        await session.execute(
                            text("""
                                UPDATE public.account_balances
                                SET balance = balance - :effect
                                WHERE id_account = :id_account
                            """),
                            {
                                "effect": db_effect,
                                "id_account": db_id_account
                            }
                        )

                        # Delete detail
                        await session.execute(
                            text("""
                                DELETE FROM public.transaction_details
                                WHERE id_detail = :id_detail
                            """),
                            {"id_detail": db_id_detail}
                        )

                # =====================================
                # 4️⃣ PROCESS DETAILS (UPDATE / INSERT)
                # =====================================
                for detail in data["transactions"]:

                    amount = Decimal(str(detail["amount"]))
                    origin = detail["origin"]
                    account_code = detail["accountCode"]

                    debit = amount if origin == "D" else Decimal("0")
                    credit = amount if origin == "C" else Decimal("0")
                    new_effect = debit - credit

                    # Get account ID
                    result = await session.execute(
                        text("""
                            SELECT id_account
                            FROM public.chart_of_accounts
                            WHERE account_code = :code
                            AND is_auxiliary = TRUE
                        """),
                        {"code": account_code}
                    )
                    acc = result.fetchone()

                    if not acc:
                        raise ValueError("Invalid auxiliary account")

                    id_account = acc[0]

                    # =============================
                    # EXISTING DETAIL
                    # =============================
                    if detail.get("id_detail"):

                        result = await session.execute(
                            text("""
                                SELECT id_account, debit, credit
                                FROM public.transaction_details
                                WHERE id_detail = :id_detail
                            """),
                            {"id_detail": detail["id_detail"]}
                        )
                        old_detail = result.fetchone()

                        if not old_detail:
                            raise ValueError("Detail not found")

                        old_id_account = old_detail[0]
                        old_debit = Decimal(str(old_detail[1]))
                        old_credit = Decimal(str(old_detail[2]))
                        old_effect = old_debit - old_credit

                        # Update detail row
                        await session.execute(
                            text("""
                                UPDATE public.transaction_details
                                SET
                                    id_account = :id_account,
                                    debit = :debit,
                                    credit = :credit
                                WHERE id_detail = :id_detail
                            """),
                            {
                                "id_detail": detail["id_detail"],
                                "id_account": id_account,
                                "debit": debit,
                                "credit": credit
                            }
                        )

                        #  Balance logic
                        if old_id_account != id_account:

                            # Reverse old account
                            await session.execute(
                                text("""
                                    UPDATE public.account_balances
                                    SET balance = balance - :old_effect
                                    WHERE id_account = :old_id
                                """),
                                {
                                    "old_effect": old_effect,
                                    "old_id": old_id_account
                                }
                            )

                            # Apply new account
                            await session.execute(
                                text("""
                                    UPDATE public.account_balances
                                    SET balance = balance + :new_effect
                                    WHERE id_account = :new_id
                                """),
                                {
                                    "new_effect": new_effect,
                                    "new_id": id_account
                                }
                            )

                        else:
                            difference = new_effect - old_effect

                            await session.execute(
                                text("""
                                    UPDATE public.account_balances
                                    SET balance = balance + :difference
                                    WHERE id_account = :id_account
                                """),
                                {
                                    "difference": difference,
                                    "id_account": id_account
                                }
                            )

                    # =============================
                    # NEW DETAIL
                    # =============================
                    else:

                        await session.execute(
                            text("""
                                INSERT INTO public.transaction_details (
                                    id_transaction,
                                    id_account,
                                    debit,
                                    credit
                                )
                                VALUES (
                                    :id_transaction,
                                    :id_account,
                                    :debit,
                                    :credit
                                )
                            """),
                            {
                                "id_transaction": id_transaction,
                                "id_account": id_account,
                                "debit": debit,
                                "credit": credit
                            }
                        )

                        await session.execute(
                            text("""
                                UPDATE public.account_balances
                                SET balance = balance + :new_effect
                                WHERE id_account = :id_account
                            """),
                            {
                                "new_effect": new_effect,
                                "id_account": id_account
                            }
                        )

        return {"message": "Transaction updated successfully"}

    except Exception as e:
        logger.exception("Error updating transaction")
        raise e
from fastapi import APIRouter, HTTPException, Query, Request, Depends
from controller.transactionManyController import TransactionManyController
from controller.GestionFileController import GestionFileController
from controller.Users import Users

router = APIRouter()
controller = GestionFileController()
transaction_many_controller = TransactionManyController()
user = Users()

def require_authenticated(request: Request):
    return user.get_current_user(request)

def require_admin(request: Request):
    current_user = user.get_current_user(request)

    if current_user.get("privillege") not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=403,
            detail="Accès réservé aux administrateurs"
        )

    return current_user

router = APIRouter(dependencies=[Depends(require_authenticated)])


@router.get("/t24/transactions/by_saisie_range")
async def get_t24_by_saisie_range(
    start_date: str = Query(..., description="Date de début YYYYMMDD"),
    end_date: str = Query(..., description="Date de fin YYYYMMDD")
):
    try:
        result = transaction_many_controller.get_transact_by_saisie_many(start_date, end_date)
        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "Erreur interne"))
        return {"status": "success", "data": result}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/t24/insert_processing_date_to_power_many")
async def insert_processing_date_to_power_many(
    request: Request,
    start_date: str = Query(..., description="Date de début YYYYMMDD"),
    end_date: str = Query(..., description="Date de fin YYYYMMDD")
):
    require_admin(request)
    try:
        result = transaction_many_controller.insert_processing_date_to_power_many(start_date, end_date)
        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "Erreur interne"))
        return {"status": "success", "data": result}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/t24/diff_many")
async def get_t24_diff_many(
    start_date: str = Query(..., description="Date de début YYYYMMDD"),
    end_date: str = Query(..., description="Date de fin YYYYMMDD")
):
    try:
        result = transaction_many_controller.get_diff_many(start_date, end_date)
        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "Erreur interne"))
        return {"status": "success", "data": result}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




@router.get("/t24/import-dates")
async def get_t24_import_dates():
    try:
        result = controller.getTransactByImportDateT24()

        if not result.get("success", False):
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "Erreur statistiques T24")
            )

        return {
            "status": "success",
            "data": result["data"],
            "count": result["count"]
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/powercard/import-dates")
async def get_powercard_import_dates():
    try:
        result = controller.getTransactByImportDatePc()

        if not result.get("success", False):
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "Erreur statistiques PowerCard")
            )

        return {
            "status": "success",
            "data": result["data"],
            "count": result["count"]
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))

api_router_transaction_many = router
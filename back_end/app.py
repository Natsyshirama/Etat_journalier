import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from api.apiCompte import api_router2   
from api.api import api_router
from api.apiPowerCard import api_router_powercard
from fastapi.middleware.cors import CORSMiddleware
from api.apiTransactionMany import router as api_router_many

app = FastAPI()

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
)
ALLOWED_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", ",".join(DEFAULT_ALLOWED_ORIGINS)).split(",")
    if origin.strip()
)


# Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(ALLOWED_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)


@app.middleware("http")
async def validate_request_origin(request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin not in ALLOWED_ORIGINS:
            return JSONResponse(
                status_code=403,
                content={"detail": "Origin absente ou non autorisée"},
            )
    return await call_next(request)

 
# Enregistrer les routes de l'API
app.include_router(api_router, prefix="/api")

app.include_router(api_router2, prefix="/api")

app.include_router(api_router_powercard, prefix="/api")

app.include_router(api_router_many, prefix="/api")
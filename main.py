from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from api.internal import info_diario, nota_explicativas
from core.database import engine
from api.accounting.accounts import router as accounting_router
from psycopg.internal import modulo_core
import logging

# --------------------------------------------------
# Logging Configuration
# --------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app_logger")

# --------------------------------------------------
# Create FastAPI App
# --------------------------------------------------
app = FastAPI(
    title="Sistema Contable - Contabilidad",
    description="API for Posting (Mayorización) de Transacciones",
    docs_url="/api/swagger",
    version="1.0.0"
)

# --------------------------------------------------
# CORS Configuration
# --------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# Startup Event (Check DB Connection)
# --------------------------------------------------
@app.on_event("startup")
async def startup():
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connected successfully")
    except Exception as e:
        logger.error(" Database connection failed")
        logger.error(str(e))

# --------------------------------------------------
# Shutdown Event
# --------------------------------------------------
@app.on_event("shutdown")
async def shutdown():
    await engine.dispose()
    logger.info(" Database connection closed")

# --------------------------------------------------
# Health Check Endpoint
# --------------------------------------------------
@app.get("/health")
async def health_check():
    return {
        "status": "OK",
        "message": "Sistema Contable funcionando correctamente"
    }

# --------------------------------------------------
# Root Endpoint
# --------------------------------------------------
@app.get("/")
async def root():
    return {
        "app": "Contabilidad API",
        "version": "1.0.0"
    }

# --------------------------------------------------
# Include Routers 
# --------------------------------------------------

app.include_router(accounting_router, prefix="/api")
app.include_router(info_diario.router, prefix="/api/info-diario")
app.include_router(nota_explicativas.router, prefix="/api/nota-explicativas")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.academics import router as academics_router
from app.api.routes.accounts import router as accounts_router
from app.api.routes.auth import router as auth_router
from app.api.routes.imports import router as imports_router
from app.api.routes.student import router as student_router
from app.core.config import get_settings
from app.db.firebase import get_rtdb_ref

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(academics_router)
app.include_router(imports_router)
app.include_router(student_router)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    db_status = "unknown"
    try:
        get_rtdb_ref("academicYears").get(shallow=True)
        db_status = "connected"
    except Exception:
        db_status = "unavailable"
    return {
        "status": "ok",
        "environment": settings.environment,
        "database": db_status,
    }

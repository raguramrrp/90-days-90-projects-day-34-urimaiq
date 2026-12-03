from contextlib import asynccontextmanager
import logging
import uuid

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import admin, auth, citizen, eligibility, schemes, support
from app.core.config import settings
from app.core.logging_config import configure_logging
from app.database.session import SessionLocal
from app.search.engine import search_engine
from app.security.rate_limit import enforce_rate_limit

configure_logging()
logger = logging.getLogger("urimaiq")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        db = SessionLocal()
        try:
            search_engine.rebuild_index(db)
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Initial search index warm-up skipped: %s", exc)
    yield


app = FastAPI(
    title="URIMAIQ API",
    description="Intelligent Government Benefits Discovery & Citizen Assistance Platform API (Versioned v1)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        logger.exception("Unhandled exception on %s", request.url.path, extra={"request_id": request_id})
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred.", "request_id": request_id},
        )


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "urimaiq-api", "version": "1.0.0"}


api_dependencies = [Depends(enforce_rate_limit)]
app.include_router(auth.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(schemes.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(eligibility.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(citizen.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(support.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(admin.router, prefix="/api/v1", dependencies=api_dependencies)

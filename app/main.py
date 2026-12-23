"""Main FastAPI Application Entrypoint."""
from datetime import datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import ensure_db_initialized, get_db_cursor
from app.routes.applications import router as applications_router
from app.routes.rules import router as rules_router
from app.routes.audit import router as audit_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_db_initialized()
    yield

app = FastAPI(
    title="Automatic Loan Approval System (ALAS) API",
    version="1.0.0",
    description="Deterministic Versioned Loan Decisioning Engine and Audit Replay Platform",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(applications_router)
app.include_router(rules_router)
app.include_router(audit_router)

# Health & readiness probes
@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/health/ready", tags=["Health"])
async def readiness_probe(response: Response):
    db_ok = False
    active_rule_id = None
    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.execute("SELECT rule_version_id FROM rule_versions WHERE status = 'ACTIVE' LIMIT 1;")
            r = cursor.fetchone()
            if r:
                active_rule_id = r["rule_version_id"]
            db_ok = True
    except Exception as e:
        db_ok = False

    if not db_ok or not active_rule_id:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "degraded",
            "database": "connected" if db_ok else "unreachable",
            "active_rule_version_id": active_rule_id
        }

    return {
        "status": "ready",
        "database": "connected",
        "active_rule_version_id": active_rule_id
    }

# Mount static files
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        idx = static_dir / "index.html"
        if idx.exists():
            return FileResponse(str(idx))
        return {"message": "ALAS Platform API Online"}

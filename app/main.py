import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from app.db.init_db import init_database
from app.routes.health import router as health_router
from app.routes.applications import router as applications_router
from app.routes.analytics import router as analytics_router

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database is initialized on startup
    db_path = os.environ.get("SQLITE_DB_PATH") or os.environ.get("DATABASE_PATH") or "app.db"
    try:
        init_database(db_path)
    except Exception as e:
        print(f"Warning during database initialization: {e}")
    yield

app = FastAPI(
    title="Automatic Loan Approval System",
    description="Enterprise fintech loan decisioning platform featuring underwriter operations and borrower self-service portals.",
    version="1.0.0",
    lifespan=lifespan
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    msg = first_error.get("msg", "Validation error")
    loc = " -> ".join(str(l) for l in first_error.get("loc", []))
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "type": "about:blank",
            "title": "Bad Request",
            "status": 400,
            "detail": f"Validation error at '{loc}': {msg}"
        }
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(health_router)
app.include_router(applications_router)
app.include_router(analytics_router)

# Mount Static Files
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/", include_in_schema=False)
def root():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "Automatic Loan Approval System API is running. Access /health or /docs."}

@app.get("/{page_name}.html", include_in_schema=False)
def get_html_page(page_name: str):
    page_file = STATIC_DIR / f"{page_name}.html"
    if page_file.exists():
        return FileResponse(str(page_file))
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"error": f"Page {page_name} not found"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=False)

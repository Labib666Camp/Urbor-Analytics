from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from routers import farmers, auth, tidal, recovery
import os
import logging

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn")

app = FastAPI(title="Urbor Analytics")

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(farmers.router, prefix="/api/v1", tags=["Farmers"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(tidal.router, prefix="/api/v1/tidal", tags=["Tidal"])
app.include_router(recovery.router, prefix="/api/v1/recovery", tags=["Recovery"])

# --- STATIC FILES CONFIGURATION ---

# Point to the frontend build directory (relative to backend/)
# Point to the static_ui directory (populated in Docker build)
# Use absolute paths to avoid WORKDIR confusion
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static_ui")

logger.info(f"Checking for static files at: {STATIC_DIR}")

# 1. Mount SvelteKit Assets (_app)
app_path = os.path.join(STATIC_DIR, "_app")
if os.path.isdir(app_path):
    app.mount("/_app", StaticFiles(directory=app_path), name="app")
    logger.info("✅ Mounted /_app")
else:
    # THIS IS CRITICAL: If this fails in Cloud Run, your CSS/JS won't load.
    logger.error(f"❌ CRITICAL: Could not find {app_path}")

# 2. Health Check for Cloud Run (Best Practice)
@app.get("/healthz")
async def health_check():
    return {"status": "ok"}

# 3. Improved SPA Handler
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    # Check if the requested path is an actual file (like favicon.ico or robots.txt)
    file_path = os.path.join(STATIC_DIR, full_path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    
    # Otherwise, serve index.html for SPA routing
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)
    
    return {"error": "Frontend files missing inside container."}
from contextlib import asynccontextmanager

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import models
from .database import Base, engine
from .routers.employees import router as employee_router
from .routers.chat import router as chat_router
from .routers.employees import router as employee_router

# Find the main project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Find the frontend folder
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create missing database tables when application starts
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Employee Management API",
    description="Employee Management System using FastAPI and SQLite",
    version="1.0.0",
    lifespan=lifespan
)

# Serve CSS and JavaScript files
app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)


# Existing welcome API
@app.get("/", tags=["Home"])
def home():
    return {
        "message": "Welcome to FastAPI project",
        "frontend": "/ui",
        "documentation": "/docs"
    }

# Open the HTML frontend
@app.get("/ui", include_in_schema=False)
def frontend():
    return FileResponse(FRONTEND_DIR / "index.html")

@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "application": "employee-management"
    }
app.include_router(employee_router)
app.include_router(chat_router)
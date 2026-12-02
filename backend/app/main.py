"""CapitolLens FastAPI Application Entry Point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import members, trades, companies, intelligence, review


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager handling application startup and shutdown."""
    # Ensure database schema is created on startup
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="CapitolLens API",
    description="Congressional Financial Intelligence Platform Core Backend API",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS middleware allowing all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers under both /api and direct paths
app.include_router(members.router, prefix="/api")
app.include_router(trades.router, prefix="/api")
app.include_router(companies.router, prefix="/api")
app.include_router(intelligence.router, prefix="/api")
app.include_router(review.router, prefix="/api")

app.include_router(members.router)
app.include_router(trades.router)
app.include_router(companies.router)
app.include_router(intelligence.router)
app.include_router(review.router)


@app.get("/")
def root():
    """Root status endpoint."""
    return {"status": "ok", "service": "CapitolLens API"}


@app.get("/health")
def health():
    """Service health check endpoint."""
    return {"status": "healthy"}

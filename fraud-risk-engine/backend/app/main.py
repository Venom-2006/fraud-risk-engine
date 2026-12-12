from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app.routers.transactions import router as transactions_router
from app.services.ml_service import ml_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create MySQL tables and indexes if they do not exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Load LightGBM + SHAP explainer once into memory
    ml_service.load_artifact()
    yield
    await engine.dispose()


app = FastAPI(
    title="Real-Time Transaction Fraud & Risk Scoring Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transactions_router)


@app.get("/api/health")
async def health_check() -> dict:
    return {
        "status": "ok",
        "model_loaded": ml_service.is_ready,
    }

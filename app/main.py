import logging
from . import ml_model
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .database import Base, engine, SessionLocal
from .routers import patients, readings, risk, auth, dashboard

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="OBIX TEST API")


@app.get("/")
def root():
    return {"message": "OBIX TEST API is running"}


@app.get("/health")
def health_check():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "up"}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "database": "down", "detail": str(e)},
        )
    finally:
        db.close()

@app.get("/ml/info")
def ml_info():
    return ml_model.get_model_info()


app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(readings.router)
app.include_router(risk.router)
app.include_router(dashboard.router)
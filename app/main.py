from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .database import Base, engine, SessionLocal
from .routers import patients, readings, risk  # add auth later

Base.metadata.create_all(bind=engine)

app = FastAPI(title="OBIX Practice API")


@app.get("/")
def root():
    return {"message": "OBIX Practice API is running"}


@app.get("/health")
def health_check():
    """
    Simple health check that ensures API is up and DB is reachable.
    """
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "up"}
    except Exception as e:
        # In real life you'd log this
        return JSONResponse(
            status_code=500,
            content={"status": "error", "database": "down", "detail": str(e)},
        )
    finally:
        db.close()


app.include_router(patients.router)
# app.include_router(readings.router)
# app.include_router(risk.router)  # enable when ready
# app.include_router(auth.router)  # later

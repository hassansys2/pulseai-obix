from fastapi import FastAPI

from .database import Base, engine
from .routers import patients, readings #, risk, auth  # adjust if some don’t exist yet

# Create tables (for demo/dev; in real projects you'd use Alembic migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="OBIX Practice API")


@app.get("/")
def root():
    return {"message": "OBIX Practice API is running"}


# Routers
# app.include_router(auth.router)
app.include_router(patients.router)
# app.include_router(readings.router)
# app.include_router(risk.router)

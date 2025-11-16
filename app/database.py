from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    future=True,
)

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    future=True,
)

# Base class for ORM models
Base = declarative_base()


def get_db():
    """Dependency-injected DB session for FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

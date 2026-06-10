"""
Database connection and session management.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool

from app.config import config
from models.database import Base
from utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

engine = create_engine(
    config.DATABASE_URL,
    poolclass=QueuePool,
    pool_size=config.DB_POOL_SIZE,
    max_overflow=config.DB_MAX_OVERFLOW,
    pool_pre_ping=True,
    echo=config.DEBUG,
    echo_pool=config.DEBUG,
)


# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Schema management
# ---------------------------------------------------------------------------


def init_db() -> None:
    """Create all tables if they do not already exist."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created/verified")
    except Exception as exc:
        logger.exception("Failed to initialize database")
        raise RuntimeError("Database initialization failed") from exc


def drop_db() -> None:
    """Drop all tables. Intended for use in tests only."""
    Base.metadata.drop_all(bind=engine)
    logger.warning("All database tables dropped")


# ---------------------------------------------------------------------------
# Connection lifecycle logging (debug only)
# ---------------------------------------------------------------------------


@event.listens_for(engine, "connect")
def _on_connect(dbapi_conn: object, connection_record: object) -> None: # pylint: disable=unused-argument
    if config.DEBUG:
        logger.debug("Database connection established")


@event.listens_for(engine, "close")
def _on_close(dbapi_conn: object, connection_record: object) -> None: # pylint: disable=unused-argument
    if config.DEBUG:
        logger.debug("Database connection closed")

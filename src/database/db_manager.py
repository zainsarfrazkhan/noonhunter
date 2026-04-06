"""Database connection and session management."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import settings
from src.database.models import Base
from src.utils.logger import get_logger

log = get_logger(__name__)


class DatabaseManager:
    """Manages the SQLAlchemy engine and session factory."""

    def __init__(self, database_url: str | None = None):
        self._url = database_url or settings.database_url
        connect_args = {}
        if self._url.startswith("sqlite"):
            connect_args["check_same_thread"] = False

        self._engine = create_engine(
            self._url,
            connect_args=connect_args,
            echo=settings.api_debug,
        )
        self._SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self._engine
        )
        log.info(f"Database initialised: {self._url}")

    def create_tables(self) -> None:
        """Create all tables if they don't exist."""
        Base.metadata.create_all(bind=self._engine)
        log.info("Database tables created / verified.")

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        """Provide a transactional database session."""
        db: Session = self._SessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_session(self) -> Session:
        """Return a raw session (caller is responsible for closing)."""
        return self._SessionLocal()


# Module-level singleton
db_manager = DatabaseManager()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a DB session."""
    db = db_manager.get_session()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

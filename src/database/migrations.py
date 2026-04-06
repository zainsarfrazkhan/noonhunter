"""Database setup / migrations helper."""
from __future__ import annotations

from src.database.db_manager import db_manager
from src.utils.logger import get_logger

log = get_logger(__name__)


def init_db() -> None:
    """Create all tables. Safe to call repeatedly."""
    db_manager.create_tables()
    log.info("Database initialised successfully.")


if __name__ == "__main__":
    init_db()

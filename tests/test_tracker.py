"""Tests for price tracker modules."""
from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from src.tracker.price_history import PriceHistoryManager


class TestPriceHistoryManager:
    """Test price history manager using an in-memory SQLite database."""

    @pytest.fixture
    def db_session(self, tmp_path):
        """Create a temporary database for testing."""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from src.database.models import Base

        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    @pytest.fixture
    def product(self, db_session):
        """Insert a test product."""
        from src.database.models import Product

        p = Product(
            product_id="TESTPROD001",
            name="Test Product",
            current_price=100.0,
        )
        db_session.add(p)
        db_session.commit()
        return p

    def test_record_price(self, db_session, product):
        mgr = PriceHistoryManager()
        record = mgr.record(db_session, "TESTPROD001", 100.0, is_available=True)
        db_session.commit()
        assert record.price == 100.0
        assert record.product_id == "TESTPROD001"

    def test_get_history(self, db_session, product):
        mgr = PriceHistoryManager()
        mgr.record(db_session, "TESTPROD001", 100.0)
        mgr.record(db_session, "TESTPROD001", 95.0)
        db_session.commit()

        history = mgr.get_history(db_session, "TESTPROD001")
        assert len(history) == 2

    def test_get_stats(self, db_session, product):
        mgr = PriceHistoryManager()
        for price in [100.0, 90.0, 80.0]:
            mgr.record(db_session, "TESTPROD001", price)
        db_session.commit()

        stats = mgr.get_stats(db_session, "TESTPROD001")
        assert stats["min"] == 80.0
        assert stats["max"] == 100.0
        assert stats["avg"] == pytest.approx(90.0)
        assert stats["count"] == 3

    def test_get_stats_empty(self, db_session):
        mgr = PriceHistoryManager()
        stats = mgr.get_stats(db_session, "NONEXISTENT")
        assert stats["min"] is None
        assert stats["count"] == 0

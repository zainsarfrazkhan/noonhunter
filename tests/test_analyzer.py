"""Tests for analyzer modules."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from src.analyzer.deal_detector import DealDetector
from src.analyzer.price_comparator import PriceComparator
from src.analyzer.review_analyzer import ReviewAnalyzer
from src.analyzer.trend_analyzer import TrendAnalyzer
from src.scraper.product_parser import ProductData


def _make_product(
    name="Test",
    price=100.0,
    orig_price=200.0,
    discount=50.0,
    rating=4.5,
    reviews=100,
) -> ProductData:
    return ProductData(
        product_id="N12345678A",
        name=name,
        current_price=price,
        original_price=orig_price,
        discount_pct=discount,
        rating=rating,
        review_count=reviews,
    )


class TestDealDetector:
    def test_rank_by_value(self):
        p1 = _make_product(name="A", discount=10.0, rating=4.0)
        p2 = _make_product(name="B", discount=50.0, rating=5.0)
        p3 = _make_product(name="C", discount=30.0, rating=3.0)
        ranked = DealDetector.rank_by_value([p1, p2, p3])
        assert ranked[0].name == "B"  # highest score: 50 * 5 = 250

    @patch("src.analyzer.deal_detector.SearchEngine.search_all_pages")
    def test_get_top_deals_filters_by_discount(self, mock_search):
        mock_search.return_value = [
            _make_product(discount=5.0),
            _make_product(discount=25.0),
            _make_product(discount=50.0),
        ]
        detector = DealDetector()
        deals = detector.get_top_deals(min_discount=20.0)
        assert all(d.discount_pct >= 20.0 for d in deals)
        assert len(deals) == 2


class TestPriceComparator:
    @patch("src.analyzer.price_comparator.SearchEngine.search_all_pages")
    def test_compare_by_query_sorted_by_price(self, mock_search):
        products = [
            _make_product(name="Expensive", price=500.0),
            _make_product(name="Cheap", price=100.0),
            _make_product(name="Middle", price=300.0),
        ]
        mock_search.return_value = products
        comparator = PriceComparator()
        result = comparator.compare_by_query("test")
        assert result["summary"]["min_price"] == 100.0
        assert result["summary"]["max_price"] == 500.0
        assert result["products"][0]["name"] == "Cheap"  # sorted asc

    def test_compare_products_empty(self):
        comparator = PriceComparator()
        result = comparator.compare_products([])
        assert result["products"] == []


class TestReviewAnalyzer:
    def test_positive_reviews(self):
        analyzer = ReviewAnalyzer()
        if not analyzer._available:
            pytest.skip("textblob not installed")

        reviews = [
            "This product is amazing! Excellent quality.",
            "Absolutely love it, great value for money!",
            "Best purchase I've made, highly recommend.",
        ]
        result = analyzer.analyse(reviews)
        assert result["overall_sentiment"] == "positive"
        assert result["positive_count"] > 0

    def test_empty_reviews(self):
        analyzer = ReviewAnalyzer()
        result = analyzer.analyse([])
        assert result["review_count"] == 0

    def test_single_review(self):
        analyzer = ReviewAnalyzer()
        if not analyzer._available:
            pytest.skip("textblob not installed")
        result = analyzer.analyse_single("Great product!")
        assert "sentiment" in result
        assert "polarity" in result


class TestTrendAnalyzer:
    @patch("src.analyzer.trend_analyzer.SearchEngine.search_all_pages")
    def test_get_trending_deduplicates(self, mock_search):
        p = _make_product()
        p.product_id = "SAME123"
        mock_search.return_value = [p, p, p]  # same product 3 times
        analyzer = TrendAnalyzer()
        results = analyzer.get_trending()
        assert len(results) == 1  # de-duplicated

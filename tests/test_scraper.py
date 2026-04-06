"""Tests for scraper modules."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from bs4 import BeautifulSoup

from src.scraper.product_parser import ProductData, ProductParser
from src.utils.helpers import calculate_discount, clean_price, clean_text, extract_product_id


# ──────────────────────────────── Helpers
class TestHelpers:
    def test_clean_price_basic(self):
        assert clean_price("AED 1,299.00") == 1299.0

    def test_clean_price_no_symbol(self):
        assert clean_price("599") == 599.0

    def test_clean_price_empty(self):
        assert clean_price("") is None

    def test_clean_text(self):
        assert clean_text("  hello   world  ") == "hello world"

    def test_calculate_discount(self):
        assert calculate_discount(1000, 750) == 25.0

    def test_calculate_discount_no_discount(self):
        assert calculate_discount(500, 600) == 0.0

    def test_extract_product_id(self):
        url = "https://www.noon.com/uae-en/laptops/dell/N12345678A/"
        assert extract_product_id(url) == "N12345678A"


# ──────────────────────────────── ProductParser
class TestProductParser:
    def _make_soup(self, html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "lxml")

    def test_parse_search_card_name(self):
        html = """
        <div>
          <a href="/uae-en/test/N99887766A/">
            <h2 class="name">Test Product</h2>
            <span class="priceNow">AED 250</span>
          </a>
        </div>
        """
        parser = ProductParser()
        card = self._make_soup(html).find("div")
        result = parser.parse_search_card(card)
        assert result.name == "Test Product"

    def test_parse_search_card_price(self):
        html = """
        <div>
          <a href="/uae-en/gadgets/N11223344A/">
            <span class="name">Widget</span>
            <span class="priceNow">AED 100.00</span>
            <span class="priceWas">AED 150.00</span>
          </a>
        </div>
        """
        parser = ProductParser()
        card = self._make_soup(html).find("div")
        result = parser.parse_search_card(card)
        assert result.current_price == 100.0
        assert result.original_price == 150.0
        assert result.discount_pct == pytest.approx(33.33, abs=0.1)

    def test_parse_product_page_no_id(self):
        html = "<html><body><h1>Product</h1></body></html>"
        parser = ProductParser()
        result = parser.parse_product_page(self._make_soup(html), "https://www.noon.com/test/")
        assert isinstance(result, ProductData)

    def test_product_data_defaults(self):
        p = ProductData()
        assert p.is_available is True
        assert p.specifications == {}


# ──────────────────────────────── SearchEngine (mocked)
class TestSearchEngine:
    @patch("src.scraper.search_engine.NoonScraper.fetch")
    def test_search_returns_list(self, mock_fetch):
        mock_fetch.return_value = BeautifulSoup(
            "<html><body></body></html>", "lxml"
        )
        from src.scraper.search_engine import SearchEngine
        engine = SearchEngine()
        results = engine.search("iphone")
        assert isinstance(results, list)

    @patch("src.scraper.search_engine.NoonScraper.fetch", side_effect=Exception("network error"))
    def test_search_handles_error(self, mock_fetch):
        from src.scraper.search_engine import SearchEngine
        engine = SearchEngine()
        results = engine.search("broken query")
        assert results == []

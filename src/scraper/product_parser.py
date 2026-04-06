"""Parse product details from noon.com HTML pages."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from bs4 import BeautifulSoup, Tag

from src.utils.helpers import clean_price, clean_text, calculate_discount
from src.utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class ProductData:
    """Structured product data extracted from noon.com."""

    product_id: str = ""
    name: str = ""
    brand: Optional[str] = None
    category: Optional[str] = None
    seller: Optional[str] = None
    current_price: Optional[float] = None
    original_price: Optional[float] = None
    discount_pct: Optional[float] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    image_url: Optional[str] = None
    product_url: Optional[str] = None
    is_available: bool = True
    delivery_info: Optional[str] = None
    description: Optional[str] = None
    specifications: dict = field(default_factory=dict)


class ProductParser:
    """Parse a BeautifulSoup tree of a noon.com product page."""

    # CSS selectors for noon.com (updated 2024)
    _SEL_NAME = '[data-qa="pdp-name"], h1.sc-dAlyuH, h1[class*="name"], h1'
    _SEL_PRICE = '[data-qa="pdp-price"] .amount, .priceNow, [class*="priceNow"]'
    _SEL_ORIG_PRICE = '[data-qa="pdp-was-price"] .amount, .priceWas, [class*="priceWas"]'
    _SEL_RATING = '[data-qa="pdp-ratings"] .ratingValue, [class*="ratingValue"]'
    _SEL_REVIEWS = '[data-qa="pdp-ratings"] .reviewCount, [class*="reviewCount"]'
    _SEL_SELLER = '[data-qa="pdp-seller-name"], [class*="sellerName"]'
    _SEL_BRAND = '[data-qa="pdp-brand-name"], [class*="brandName"]'
    _SEL_IMAGE = '[data-qa="pdp-image"] img, .sc-product-image img'
    _SEL_DELIVERY = '[data-qa="pdp-delivery-info"], [class*="deliveryInfo"]'
    _SEL_AVAILABILITY = '[data-qa="pdp-add-to-cart"], [class*="addToCart"]'

    def parse_product_page(self, soup: BeautifulSoup, url: str = "") -> ProductData:
        """Extract all product fields from a product detail page soup."""
        data = ProductData()
        data.product_url = url

        # Extract product ID from URL
        if url:
            match = re.search(r"/([A-Z0-9]{8,}[A-Z])/?", url)
            if match:
                data.product_id = match.group(1)

        data.name = self._text(soup, self._SEL_NAME)
        data.brand = self._text(soup, self._SEL_BRAND) or None
        data.seller = self._text(soup, self._SEL_SELLER) or None
        data.delivery_info = self._text(soup, self._SEL_DELIVERY) or None

        # Prices
        price_raw = self._text(soup, self._SEL_PRICE)
        orig_raw = self._text(soup, self._SEL_ORIG_PRICE)
        data.current_price = clean_price(price_raw)
        data.original_price = clean_price(orig_raw)

        if data.current_price and data.original_price:
            data.discount_pct = calculate_discount(data.original_price, data.current_price)
        else:
            # Try meta tags
            data.discount_pct = self._meta_discount(soup)

        # Rating
        rating_raw = self._text(soup, self._SEL_RATING)
        if rating_raw:
            try:
                data.rating = float(re.sub(r"[^\d.]", "", rating_raw))
            except ValueError:
                pass

        # Review count
        review_raw = self._text(soup, self._SEL_REVIEWS)
        if review_raw:
            nums = re.findall(r"\d+", review_raw.replace(",", ""))
            if nums:
                data.review_count = int(nums[0])

        # Image
        img_tag = soup.select_one(self._SEL_IMAGE)
        if img_tag:
            data.image_url = img_tag.get("src") or img_tag.get("data-src")

        # Availability
        add_btn = soup.select_one(self._SEL_AVAILABILITY)
        data.is_available = add_btn is not None

        # Category from breadcrumbs
        breadcrumbs = soup.select('[data-qa="breadcrumb"] a, nav[aria-label] a')
        if breadcrumbs:
            data.category = clean_text(breadcrumbs[-1].get_text())

        return data

    # ---------------------------------------------------------------- search card
    def parse_search_card(self, card: Tag, base_url: str = "https://www.noon.com") -> ProductData:
        """Parse a single product card from a search results page."""
        data = ProductData()

        # Product link
        link = card.select_one("a[href]")
        if link:
            href = link.get("href", "")
            data.product_url = href if href.startswith("http") else base_url + href
            match = re.search(r"/([A-Z0-9]{8,}[A-Z])/?", data.product_url)
            if match:
                data.product_id = match.group(1)

        # Name
        name_el = card.select_one(
            '[data-qa="product-name"], [class*="productName"], '
            '[class*="name"], .name, h2, h3'
        )
        data.name = clean_text(name_el.get_text()) if name_el else ""

        # Prices
        price_el = card.select_one('[data-qa="price-now"], [class*="priceNow"], .price')
        orig_el = card.select_one('[data-qa="price-was"], [class*="priceWas"]')
        data.current_price = clean_price(price_el.get_text() if price_el else "")
        data.original_price = clean_price(orig_el.get_text() if orig_el else "")

        if data.current_price and data.original_price:
            data.discount_pct = calculate_discount(data.original_price, data.current_price)

        # Rating
        rating_el = card.select_one('[class*="rating"], .rating-value')
        if rating_el:
            try:
                data.rating = float(re.sub(r"[^\d.]", "", rating_el.get_text()))
            except ValueError:
                pass

        # Image
        img = card.select_one("img")
        if img:
            data.image_url = img.get("src") or img.get("data-src")

        return data

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _text(soup: BeautifulSoup, selector: str) -> str:
        el = soup.select_one(selector)
        return clean_text(el.get_text()) if el else ""

    @staticmethod
    def _meta_discount(soup: BeautifulSoup) -> Optional[float]:
        meta = soup.find("meta", {"property": "product:price:amount"})
        if meta:
            return None
        # Try to find badge text like "20% OFF"
        badges = soup.select('[class*="discount"], [class*="badge"], [class*="offer"]')
        for badge in badges:
            text = badge.get_text()
            m = re.search(r"(\d+)\s*%", text)
            if m:
                return float(m.group(1))
        return None

"""Common utility functions."""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode, urljoin, urlparse


def clean_price(raw: str) -> Optional[float]:
    """Extract a float price value from a raw price string like 'AED 1,299.00'."""
    if not raw:
        return None
    cleaned = re.sub(r"[^\d.]", "", raw.replace(",", ""))
    try:
        return float(cleaned)
    except ValueError:
        return None


def clean_text(text: str) -> str:
    """Strip whitespace and normalise unicode."""
    if not text:
        return ""
    normalised = unicodedata.normalize("NFKD", text)
    return " ".join(normalised.split())


def calculate_discount(original: float, current: float) -> float:
    """Return percentage discount, clamped to [0, 100]."""
    if original <= 0 or current >= original:
        return 0.0
    return round((original - current) / original * 100, 2)


def build_search_url(base: str, query: str, page: int = 1, **filters) -> str:
    """Build a noon.com search URL from query and filter kwargs."""
    params: Dict[str, Any] = {"q": query}
    if page > 1:
        params["page"] = page
    params.update(filters)
    return f"{base}?{urlencode(params)}"


def extract_product_id(url: str) -> Optional[str]:
    """Try to pull noon's internal product ID from a product URL."""
    # e.g. /uae-en/laptops-uae/dell-xps-15-9530/N47890527A/
    match = re.search(r"/([A-Z0-9]{8,}[A-Z])/?$", url)
    if match:
        return match.group(1)
    # fallback: last path segment
    path = urlparse(url).path.rstrip("/")
    return path.split("/")[-1] or None


def chunk_list(lst: List[Any], size: int) -> List[List[Any]]:
    """Split *lst* into consecutive chunks of *size*."""
    return [lst[i : i + size] for i in range(0, len(lst), size)]


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert *value* to float, returning *default* on failure."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """Convert *value* to int, returning *default* on failure."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default

"""AI-powered natural language product search using OpenAI."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from config.settings import settings
from src.scraper.product_parser import ProductData
from src.scraper.search_engine import SearchEngine
from src.utils.logger import get_logger

log = get_logger(__name__)


class SmartSearch:
    """Natural language product search powered by OpenAI (optional).

    Falls back to standard keyword search when OpenAI is not configured.
    """

    _SYSTEM_PROMPT = (
        "You are a helpful shopping assistant for noon.com UAE. "
        "Extract the following from the user's query and respond ONLY with valid JSON:\n"
        '{"keywords": "<main search terms>", "max_price": <number or null>, '
        '"min_price": <number or null>, "min_rating": <number or null>, '
        '"brand": "<brand or null>", "sort_by": "<popularity|price_asc|price_desc|rating>"}'
    )

    def __init__(self, search_engine: SearchEngine | None = None):
        self._search = search_engine or SearchEngine()
        self._client = None

        if settings.openai_enabled:
            try:
                from openai import OpenAI  # type: ignore
                self._client = OpenAI(api_key=settings.openai_api_key)
            except ImportError:
                log.warning("openai package not installed.")

    # ---------------------------------------------------------------- public
    def search(self, natural_query: str, limit: int = 20) -> Dict:
        """Parse *natural_query* with AI and return matching products."""
        params = self._parse_query(natural_query)
        log.info(f"Smart search params: {params}")

        products = self._search.search(
            query=params.get("keywords", natural_query),
            min_price=params.get("min_price"),
            max_price=params.get("max_price"),
            min_rating=params.get("min_rating"),
            brand=params.get("brand"),
            sort_by=params.get("sort_by", "popularity"),
        )

        return {
            "query": natural_query,
            "parsed_params": params,
            "results": [self._to_dict(p) for p in products[:limit]],
            "count": len(products[:limit]),
        }

    # ---------------------------------------------------------------- private
    def _parse_query(self, query: str) -> Dict[str, Any]:
        """Use OpenAI to extract structured search parameters from query."""
        if not self._client:
            return {"keywords": query, "sort_by": "popularity"}

        try:
            resp = self._client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": self._SYSTEM_PROMPT},
                    {"role": "user", "content": query},
                ],
                temperature=0,
                max_tokens=200,
            )
            raw = resp.choices[0].message.content.strip()
            return json.loads(raw)
        except Exception as exc:
            log.warning(f"OpenAI parse failed, using raw query: {exc}")
            return {"keywords": query, "sort_by": "popularity"}

    @staticmethod
    def _to_dict(p: ProductData) -> Dict:
        return {
            "product_id": p.product_id,
            "name": p.name,
            "brand": p.brand,
            "current_price": p.current_price,
            "original_price": p.original_price,
            "discount_pct": p.discount_pct,
            "rating": p.rating,
            "review_count": p.review_count,
            "url": p.product_url,
            "image_url": p.image_url,
        }

#!/usr/bin/env python3
"""CLI script to run the noon.com product scraper."""
from __future__ import annotations

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.scraper.search_engine import SearchEngine
from src.utils.logger import get_logger

log = get_logger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Scrape noon.com products")
    parser.add_argument("query", help="Search query")
    parser.add_argument("--pages", type=int, default=3, help="Number of pages to scrape")
    parser.add_argument("--min-price", type=float, default=None)
    parser.add_argument("--max-price", type=float, default=None)
    parser.add_argument("--min-rating", type=float, default=None)
    parser.add_argument("--brand", default=None)
    parser.add_argument("--sort", default="popularity")
    parser.add_argument("--output", default=None, help="Output JSON file path")
    args = parser.parse_args()

    engine = SearchEngine()
    log.info(f"Searching for: {args.query!r} ({args.pages} pages)")

    results = engine.search_all_pages(
        query=args.query,
        max_pages=args.pages,
        min_price=args.min_price,
        max_price=args.max_price,
        min_rating=args.min_rating,
        brand=args.brand,
        sort_by=args.sort,
    )

    data = [
        {
            "product_id": p.product_id,
            "name": p.name,
            "brand": p.brand,
            "current_price": p.current_price,
            "original_price": p.original_price,
            "discount_pct": p.discount_pct,
            "rating": p.rating,
            "review_count": p.review_count,
            "url": p.product_url,
        }
        for p in results
    ]

    if args.output:
        with open(args.output, "w") as f:
            json.dump(data, f, indent=2)
        log.info(f"Saved {len(data)} products to {args.output}")
    else:
        print(json.dumps(data, indent=2))

    print(f"\n✅ Scraped {len(data)} products.")


if __name__ == "__main__":
    main()

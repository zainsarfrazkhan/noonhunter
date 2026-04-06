#!/usr/bin/env python3
"""CLI script to run the price tracker."""
from __future__ import annotations

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.migrations import init_db
from src.tracker.price_tracker import PriceTracker
from src.utils.logger import get_logger

log = get_logger(__name__)


def main():
    parser = argparse.ArgumentParser(description="NoonHunter Price Tracker")
    subparsers = parser.add_subparsers(dest="command")

    # Add command
    add_p = subparsers.add_parser("add", help="Start tracking a product")
    add_p.add_argument("url", help="noon.com product URL")

    # Remove command
    rm_p = subparsers.add_parser("remove", help="Stop tracking a product")
    rm_p.add_argument("product_id", help="Product ID to stop tracking")

    # Check command
    subparsers.add_parser("check", help="Check all tracked products for price changes")

    # List command
    subparsers.add_parser("list", help="List all tracked products")

    args = parser.parse_args()

    init_db()
    tracker = PriceTracker()

    if args.command == "add":
        pid = tracker.add_product(args.url)
        if pid:
            print(f"✅ Now tracking: {pid}")
        else:
            print("❌ Failed to track product.")
            sys.exit(1)

    elif args.command == "remove":
        ok = tracker.remove_product(args.product_id)
        print(f"{'✅ Removed' if ok else '❌ Not found'}: {args.product_id}")

    elif args.command == "check":
        results = tracker.check_all()
        changed = [r for r in results if r.get("price_changed")]
        print(f"✅ Checked {len(results)} products. {len(changed)} price changes.")
        for r in changed:
            print(f"  {r['product_id']}: {r['old_price']} → {r['new_price']} AED")

    elif args.command == "list":
        products = tracker.get_tracked_products()
        print(json.dumps(products, indent=2))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()

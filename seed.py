#!/usr/bin/env python3
"""Create or rebuild the offline question database."""

import argparse
from pathlib import Path

from practice.database import initialize


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true", help="replace curriculum data")
    parser.add_argument("--database", type=Path, default=Path(__file__).parent / "data" / "practice.db")
    args = parser.parse_args()
    count = initialize(args.database, args.rebuild)
    print(f"Database ready: {args.database} ({count:,} questions)")

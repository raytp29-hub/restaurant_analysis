"""
Fill missing restaurant addresses from Overture Maps (release 2026-12-16.0).

Usage:
    python scripts/fill_addresses.py            # preview, no writes
    python scripts/fill_addresses.py --apply    # save

Only empty addresses are filled. address_source records where they come from.
Matches are listed in data/reference/overture_addresses.csv.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SOURCE = "Overture Maps 2026-12-16.0"
REFERENCE = ROOT / "data/reference/overture_addresses.csv"


def postcode(address):
    match = re.search(r"\b\d{5}\b", address or "")
    return match[0] if match else None


def plan(restaurants, reference):
    """Return (updates, skipped) for (id, name, address) rows and the reference rows."""
    stored = {rid: (name, address) for rid, name, address in restaurants}
    updates, skipped = [], []
    for row in reference:
        rid = int(row["restaurant_id"])
        name, address = stored.get(rid, (None, None))
        if name is None or name.strip() != row["name"].strip():
            skipped.append((row["name"], "different or missing restaurant"))
        elif (address or "").strip():
            skipped.append((row["name"], "already has an address"))
        else:
            updates.append({"rid": rid, "address": row["address"], "source": SOURCE})
    return updates, skipped


def main(apply=False):
    from sqlalchemy import text
    from restaurant_scraper.database.connection import engine

    with REFERENCE.open(encoding="utf-8-sig", newline="") as f:
        reference = list(csv.DictReader(f))
    with engine.begin() as conn:
        rows = [tuple(r) for r in conn.execute(text("SELECT id, name, address FROM restaurants"))]
        updates, skipped = plan(rows, reference)
        if apply and updates:
            conn.execute(text("ALTER TABLE restaurants ADD COLUMN IF NOT EXISTS address_source text"))
            conn.execute(text(
                "UPDATE restaurants SET address = :address, address_source = :source "
                "WHERE id = :rid AND coalesce(trim(address), '') = ''"), updates)
    before = sum(bool(postcode(r[2])) for r in rows)
    print(f"Restaurants: {len(rows)}, with postcode: {before} -> {before + len(updates)}")
    print("New postcodes:", Counter(postcode(u["address"]) for u in updates).most_common())
    if skipped:
        print("Skipped:", skipped)
    print("Saved." if apply else "Preview only. No changes. Add --apply to save.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true")
    main(parser.parse_args().apply)

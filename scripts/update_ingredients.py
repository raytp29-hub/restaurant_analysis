"""
Populate menu_item_ingredients with the ingredients named in each priced dish.

Usage:
    python scripts/update_ingredients.py            # rebuild the table
    python scripts/update_ingredients.py --dry-run  # show counts, no writes

Idempotent: always rebuilt from menu_items. Run it after update_categories.py.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from restaurant_scraper.database.connection import engine
from restaurant_scraper.database.models import MenuItem, MenuItemIngredient
from restaurant_scraper.menu_ingredients import ingredient_rows


def main(dry_run=False):
    table = MenuItemIngredient.__table__
    with engine.begin() as conn:
        # Same population as fact_menu in Power BI: dishes with a price.
        items = [tuple(row) for row in conn.execute(
            select(MenuItem.id, MenuItem.dish_name, MenuItem.category)
            .where(MenuItem.price.is_not(None))
        )]
        rows = ingredient_rows(items)
        if not dry_run:
            if not rows:
                raise SystemExit("No ingredients found: table left unchanged.")
            table.create(conn, checkfirst=True)
            conn.execute(table.delete())
            conn.execute(table.insert(), rows)
    food = [i for i in items if i[2] != "Bevande"]
    covered = len({r["menu_item_id"] for r in rows})
    share = covered / len(food) if food else 0
    print(f"Food items: {len(food)}, with at least one ingredient: {covered} ({share:.0%})")
    print("Most frequent:", Counter(r["ingredient"] for r in rows).most_common(10))
    print("Preview only. No changes." if dry_run else f"Saved {len(rows)} rows.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true")
    main(parser.parse_args().dry_run)

"""Add missing source cuisine links. Existing associations are preserved."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def labels(raw):
    for part in (raw or "").split(","):
        name = " ".join(part.split())
        if name:
            yield name


def plan(restaurants, names, links):
    canonical = {name.casefold(): name for name in sorted(names)}
    seen = {(rid, name.casefold()) for rid, name in links}
    for rid, raw in restaurants:
        for name in labels(raw):
            key = name.casefold()
            if (rid, key) not in seen:
                seen.add((rid, key))
                yield rid, canonical.setdefault(key, name)


def sync(session, apply=False):
    from restaurant_scraper.database.models import Restaurant, CuisineType, RestaurantCuisine

    types = {c.name: c for c in session.query(CuisineType)}
    restaurants = session.query(Restaurant.id, Restaurant.cuisine_type).order_by(Restaurant.id)
    links = session.query(RestaurantCuisine.restaurant_id, CuisineType.name).join(
        CuisineType, CuisineType.id == RestaurantCuisine.cuisine_type_id
    )
    pending = list(plan(restaurants, types, links))
    new_names = sorted({name for _, name in pending} - types.keys())
    print(f"New cuisines: {new_names}")
    print(f"Missing links: {len(pending)} for {len({rid for rid, _ in pending})} restaurants")
    if apply:
        for name in new_names:
            types[name] = CuisineType(name=name)
            session.add(types[name])
        session.flush()
        session.add_all([
            RestaurantCuisine(restaurant_id=rid, cuisine_type_id=types[name].id)
            for rid, name in pending
        ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Commit missing associations")
    args = parser.parse_args()
    from restaurant_scraper.database.connection import SessionLocal

    with SessionLocal.begin() as session:
        from sqlalchemy import text
        if args.apply:
            session.execute(text("LOCK TABLE cuisine_types, restaurant_cuisines IN SHARE ROW EXCLUSIVE MODE"))
        else:
            session.execute(text("SET TRANSACTION READ ONLY"))
        sync(session, args.apply)
    print("Committed." if args.apply else "Preview only. No changes.")

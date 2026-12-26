"""Read-only coverage and duplicate checks for the PostgreSQL dataset."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from restaurant_scraper.database.connection import engine

CHECKS = [
    """SELECT count(*) AS restaurants, count(rating_avg) AS rated,
       count(nullif(trim(cuisine_type), '')) AS with_cuisine,
       count(*) FILTER (WHERE latitude IS NOT NULL AND longitude IS NOT NULL) AS geocoded,
       count(source_url) - count(DISTINCT source_url) AS repeated_urls
       FROM restaurants""",
    """SELECT count(*) AS dishes, count(price) AS priced,
       count(*) FILTER (WHERE price <= 0) AS nonpositive_prices,
       count(DISTINCT restaurant_id) AS with_menu,
       count(DISTINCT restaurant_id) FILTER (WHERE price IS NOT NULL) AS with_priced_menu,
       count(*) - count(DISTINCT (restaurant_id, dish_name)) AS repeated_dish_names
       FROM menu_items""",
    """SELECT count(*) AS cuisine_links, count(DISTINCT restaurant_id) AS linked_restaurants
       FROM restaurant_cuisines""",
]

if __name__ == "__main__":
    with engine.begin() as connection:
        connection.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        for query in CHECKS:
            for label, value in connection.exec_driver_sql(query).one()._mapping.items():
                print(f"{label}: {value}")

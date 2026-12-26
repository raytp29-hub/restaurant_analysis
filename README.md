# Catania Restaurant Market Analysis

End-to-end analysis of the restaurant market in Catania, from web scraping to a Power BI dashboard: 230 restaurants, 129,947 TripAdvisor reviews counted and 2,599 priced menu items.

**[Live Dashboard →](https://app.powerbi.com/view?r=eyJrIjoiZTk1MWE5NjUtMGVmMS00NjU4LTg0ZmEtYTQ4NWExMGJmNWZhIiwidCI6Ijc0NTkwNTUzLTkzMjYtNDE4Yi04MDA2LTI4ODQzNjhjYTNmMiJ9&pageName=3bfe2ebd104db06a54a6)**  ·  **[Portfolio →](https://biagiospada.dev)**

---

## Key findings

Snapshot: October 2026.

1. **The largest segment has no quality edge.** 76 of 230 restaurants (33%) combine Italian cuisine and seafood, yet their average rating is 4.40 against 4.38 for the others.
2. **Visibility, not rating, separates restaurants.** 86% score between 4.0 and 4.9, while the top 10% (23 restaurants) collect 42% of all reviews.
3. **Price does not explain success.** Across the 26 restaurants with a full menu, the median dish price is not significantly correlated with rating (r = 0.00) or with review count (r = 0.13).
4. **Competition is concentrated.** Three postcodes (95131, 95129, 95124) hold 65% of the 218 restaurants with a known postcode.
5. **Pistachio is as common as potato.** Each is named in 19 of the 26 full menus (73%), ahead of salmon (18) and tuna (17). These are minimums: only ingredients written in the dish name are counted.

## Limitations

- The data is a sample of TripAdvisor listings, not a census of the city.
- Full menus are available for 26 of 230 restaurants, almost all mid-range, so price tiers cannot be compared.
- Review counts are cumulative and only approximate popularity. Low density in an area may mean low foot traffic, not an opportunity.
- 68 addresses missing on TripAdvisor were filled from Overture Maps; 12 restaurants still have no known postcode.
- Margins are theoretical: they use industry food-cost benchmarks, not real costs.

## Architecture

```
TripAdvisor ──→ Scrapy + Playwright ──→ PostgreSQL ──→ Power BI
                                            ↑
                            Python: geocoding, menu categories
```

| Stage | Tool | What it does |
|---|---|---|
| Scraping | Scrapy, Playwright | Name, rating, review count, price range, cuisine, address, menu |
| Storage | PostgreSQL, SQLAlchemy | Relational schema; updates never overwrite stored data with missing values |
| Enrichment | Python, geopy, Overture Maps | Coordinates for all 230 restaurants |
| Categorisation | Python | Rule-based, unit-tested dish categories in Italian, English and Thai |
| Ingredients | Python | Ingredients named in each dish, in Italian and English |
| Modelling | Power BI, DAX | Star schema, 88 measures |

## Data model

```
dim_cuisine ──< bridge_restaurant_cuisine >── dim_restaurant ──< fact_menu >── food_cost_benchmark
                                                                    │
                                                                    └──< menu_item_ingredients
```

## Dashboard

| Page | Question |
|---|---|
| Executive Summary | What are the main findings? |
| Overview | Who is in the market, and where? |
| Geography | Where is competition concentrated? |
| Menu Economics | How do prices and estimated margins vary? |
| Menu Ingredients | Which ingredients do menus name, and how often are they reused? |
| Bill & Waste Simulation | What is the effect of order mix and food waste on the margin per guest? |

**Menu Ingredients counts literal mentions only.** About 39% of food items name a known ingredient; recipes are never guessed, so every share is a minimum.

**Bill & Waste Simulation is a what-if tool.** The share of guests ordering each course (starter 40%, first course 65%, main course 55%, dessert 30%) is a provisional assumption, not a result of the data. All four values live in the `order_mix` table.

The report is stored as a Power BI project. Build the ingredient table once with `python scripts/update_ingredients.py`, then open `dashboard/CataniaRestaurants.pbip` in Power BI Desktop and select **Refresh**. It reads PostgreSQL at `localhost:5432`, database `restaurants`.

## Setup

Requires Python 3.10+, PostgreSQL and Power BI Desktop. In PowerShell, from the repository root:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
Copy-Item .env.example .env
Copy-Item restaurant_scraper/database/config.example.py restaurant_scraper/database/config.py
```

Set the PostgreSQL credentials in `.env`, then create the database and its tables:

```powershell
createdb -U postgres restaurants
python -X utf8 -c "from restaurant_scraper.database.connection import init_db; init_db()"
```

The spider respects `robots.txt` and identifies itself. In December 2026 TripAdvisor answered it with HTTP 403, so the analysis relies on the data already collected.

## Checks

```powershell
python -m pytest -q test_parsing.py test_categorization.py test_menu_ingredients.py test_fill_addresses.py test_cuisine_sync.py test_discovery.py
python scripts/audit_data.py                     # coverage and duplicates, read-only
python scripts/update_categories.py --dry-run    # category preview, no writes
python scripts/update_ingredients.py --dry-run   # ingredient preview, no writes
python scripts/fill_addresses.py                 # missing addresses from Overture Maps, preview only
python scripts/add_cuisines.py                   # missing cuisine links, preview only
```

Do not run plain `pytest` on a working database: `test_database.py` writes sample records.

## Author

**Biagio Spada**, Data Analyst

- Portfolio: [biagiospada.dev](https://biagiospada.dev)
- LinkedIn: [linkedin.com/in/biagio-spada](https://linkedin.com/in/biagio-spada)
- GitHub: [github.com/raytp29](https://github.com/raytp29)

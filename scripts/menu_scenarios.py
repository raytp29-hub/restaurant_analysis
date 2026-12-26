"""Read-only exploratory menu analysis. Run from project root with python -m scripts.menu_scenarios."""
import csv

from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from restaurant_scraper.ingredients import reports
from restaurant_scraper.recipes import comparison, exposure

# Illustrative probabilities of ordering one portion per guest.
SCENARIOS = {
    "completo": (1, 1, 1, 1),
    "esempio": (.4, .65, .55, .3),
}
FOOD_COST = .30
COURSES = ("Antipasti", "Primi", "Secondi", "Dolci")
def analyze(rows):
    courses = defaultdict(lambda: defaultdict(list))
    rows = list(rows)
    for rid, name, dish, cat, price in rows:
        key = rid, name
        course = "Secondi" if cat in ("Carne", "Pesce") else cat
        if price is not None and course in COURSES:
            courses[key][course].append(float(price))
    tickets = []
    for (rid, name), groups in courses.items():
        if not all(groups.get(c) for c in COURSES):
            continue
        prices = [mean(groups[c]) for c in COURSES]
        for scenario, probabilities in SCENARIOS.items():
            ticket = sum(p * price for p, price in zip(probabilities, prices))
            tickets.append([rid, name, scenario, *map(lambda v: round(v, 2), prices),
                            round(ticket, 2), round(ticket * FOOD_COST, 2),
                            round(ticket * (1 - FOOD_COST), 2)])
    return tickets, reports(rows)


def main():
    from restaurant_scraper.database.connection import engine
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        tickets, (ingredients, summary, audit) = analyze(conn.exec_driver_sql("""
            SELECT r.id, r.name, m.dish_name, m.category, m.price
            FROM restaurants r JOIN menu_items m ON r.id=m.restaurant_id
            ORDER BY r.id, m.id
        """))
    extended, origins, scenarios = comparison(audit, summary)
    levels, overview = exposure(ingredients, origins, scenarios)
    out = Path("data/processed")
    out.mkdir(parents=True, exist_ok=True)
    for filename, header, rows in [
        ("deperibilita_dettaglio", ["id","locale","scenario","ingrediente","voci_dichiarate","voci_inferite","voci_totali","deperibilita","singolo_alta"], levels),
        ("deperibilita_scenari", ["id","locale","scenario","voci","voci_coperte","ingredienti","riutilizzati","alta","media","bassa","da_verificare","singoli_alta","singoli_alta_solo_inferiti","singoli_alta_con_riuso_potenziale"], overview),
        ("ticket", ["id","locale","scenario",*COURSES,"ticket_eur","materie_eur","residuo_eur"], tickets),
        ("ingredienti", ["id","locale","ingrediente","voci_menu","piatti","famiglia","deperibilita_ipotizzata","verifica_prioritaria"], ingredients),
        ("riutilizzo", ["id","locale","voci_non_bevande","voci_riconosciute","copertura_pct","ingredienti","riutilizzati","riutilizzo_pct","singoli_alta"], summary),
        ("ricette_menu", ["id","locale","piatto","categoria","dichiarati","ricetta","inferiti"], extended),
        ("origine_ingredienti", ["id","locale","ingrediente","voci_dichiarate","voci_inferite","voci_totali"], origins),
        ("confronto_riutilizzo", ["id","locale","voci","coperte_dichiarate","nuove_da_ricette","coperte_totali","ingredienti_dichiarati","riutilizzati_dichiarati","ingredienti_totali","riutilizzati_totali"], scenarios),
        ("verifica_menu", ["id","locale","piatto","categoria","ingredienti"], audit),
    ]:
        with (out / (filename + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(header)
            writer.writerows(rows)
    for scenario in SCENARIOS:
        values = [r[7] for r in tickets if r[2] == scenario]
        if values:
            print(scenario, len(values), round(mean(values), 2), round(median(values), 2))
    print("Ingredienti:", len(ingredients), "singoli:", sum(r[3]==1 for r in ingredients),
          "locali:", len({r[0] for r in ingredients}))


if __name__ == "__main__":
    main()

"""Build offline simulator and Power BI sensitivity table from menu_scenarios outputs."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed"


def cost(ticket, food_pct, waste_pct):
    if not (ticket > 0 and 0 <= food_pct <= 100 and 0 <= waste_pct < 100):
        raise ValueError("Invalid ticket, food cost or waste")
    return ticket * food_pct / (100 - waste_pct)


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def build():
    tickets = read("ticket")
    profiles = read("deperibilita_scenari")
    ids = {r["id"] for r in tickets}
    for rows, scenarios in [(tickets, ("completo", "esempio")), (profiles, ("osservato", "esteso"))]:
        keys = [(r["id"], r["scenario"]) for r in rows if r["id"] in ids]
        if sorted(keys) != sorted((rid,s) for rid in ids for s in scenarios) or not ids:
            raise ValueError("Missing or repeated scenario")
    data = json.dumps([tickets, profiles], ensure_ascii=False).replace("<", r"\u003c")
    html = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    (OUT / "simulatore.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
    with (OUT / "food_cost.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id","locale","scenario_ingredienti","tipo_ticket","ticket_eur","food_cost_base_pct",
                    "spreco_pct","food_cost_effettivo_pct","acquisti_eur","spreco_eur","residuo_eur"])
        for r in tickets:
            t = float(r["ticket_eur"])
            for scenario in ("osservato", "esteso"):
                for waste in range(21):
                    c = cost(t, 30, waste)
                    w.writerow([r["id"],r["locale"],scenario,r["scenario"],t,30,waste,
                                round(100*c/t,6),round(c,6),round(c-cost(t,30,0),6),round(t-c,6)])


if __name__ == "__main__":
    build()

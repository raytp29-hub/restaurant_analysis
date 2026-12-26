import csv

from scripts.fill_addresses import REFERENCE, plan, postcode


def test_only_empty_addresses_of_the_same_restaurant():
    reference = [{"restaurant_id": str(i), "name": n, "address": "Via Etnea 1, 95131 Catania"}
                 for i, n in [(1, "A"), (2, "B"), (3, "C"), (4, "D"), (5, "E")]]
    stored = [(1, "A", None), (2, "B", " "), (3, "C", "Via Roma 2"), (4, "Other", None)]
    updates, skipped = plan(stored, reference)
    assert [u["rid"] for u in updates] == [1, 2]
    assert [name for name, _ in skipped] == ["C", "D", "E"]


def test_reference_file():
    with REFERENCE.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len({r["restaurant_id"] for r in rows}) == len(rows) > 0
    assert all(postcode(r["address"]).startswith("951") and r["address"].endswith(" Catania") for r in rows)

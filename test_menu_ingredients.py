import pytest

from restaurant_scraper.menu_ingredients import INGREDIENTS, extract, ingredient_rows


@pytest.mark.parametrize("dish,category,expected", [
    ("Spada e gamberoni / Swordfish and prawns", "Pesce", {"Swordfish", "Prawn"}),
    ("Caffè e pistacchi", "Dolci", {"Coffee", "Pistachio"}),
    ("Pizza senza mozzarella", "Pizze", set()),
    ("Sweet potatoes", "Contorni", set()),
    ("Purè con noce moscata", "Contorni", set()),
    ("Melanzane alla sarda", "Contorni", {"Aubergine"}),
    ("Spaghetti al nero di seppia", "Primi", set()),
    ("Coppa stracciatella", "Dolci", set()),
    ("Stracciatella e alici", "Antipasti", {"Stracciatella", "Anchovy"}),
    ("Limonata al limone", "Bevande", set()),
    # Recipes are never inferred.
    ("Norma", "Primi", set()),
    ("Zuppa di pesce", "Primi", set()),
    (None, None, set()),
])
def test_extract(dish, category, expected):
    assert set(extract(dish, category)) == expected


def test_rows_share_the_key_of_repeated_dishes():
    rows = ingredient_rows([(1, "Polpo ", "Pesce"), (2, "POLPO", "Pesce"), (3, "Norma", "Primi")])
    assert [(r["menu_item_id"], r["ingredient"], r["dish_key"]) for r in rows] == [
        (1, "Octopus", "polpo"), (2, "Octopus", "polpo")]


def test_each_word_belongs_to_one_ingredient():
    words = [w for group in INGREDIENTS.values() for ws in group.values() for w in ws.split()]
    assert len(words) == len(set(words))

import pytest
from restaurant_scraper.recipes import comparison, infer
from restaurant_scraper.ingredients import reports


@pytest.mark.parametrize("dish,category", [
    ("Carbonara di mare","Primi"), ("Pizza carbonara","Pizze"),
    ("Torta caprese","Dolci"), ("Caprese di gambero rosso","Antipasti"),
    ("Margherita sbagliata","Pizze"), ("Norma / senza ricotta","Primi"),
    ("Pad Prik Normai","Primi"), ("Norma / carbonara","Primi"),
    ("Tiramisù vegano","Dolci"), ("Capricciosa o parmigiana?","Pizze"),
])
def test_skip_variants(dish, category):
    assert infer(dish, category, set()) == ("", set())


def test_sources():
    assert infer("Spaghetti alla Carbonara / Carbonara Spaghetti", "Primi", {"uovo"}) == (
        "Carbonara", {"guanciale", "pecorino", "pepe"})
    assert infer("Tiramisù","Dolci",set())[0] == "Tiramisù"
    assert infer("Norma / Норма", "Primi", set())[1] == {"melanzana","pomodoro","ricotta salata","basilico"}


def test_comparison():
    _, summary, audit = reports([(1,"A","Parmigiana di melanzane","Contorni",9),
                                 (1,"A","Norma","Primi",8),(2,"B","Norma","Primi",10)])
    extended, details, totals = comparison(audit, summary)
    assert extended[0][4] == "melanzana" and "melanzana" not in extended[0][-1]
    assert [1,"A","melanzana",1,1,2] in details
    assert [2,"B","melanzana",0,1,1] in details
    assert totals[0][2:6] == [2,1,1,2]
    assert totals[1][-1] == 0


def test_recipe_levels():
    from restaurant_scraper.recipes import RULES, LEVELS
    assert all(label in LEVELS for *_, items in RULES for label in items.split(","))
    assert infer("52 Tom Kha Kai", "Carne", set())[1] == {"pollo","latte di cocco","galanga"}
    assert infer("Risotto alla marinara","Pizze",set()) == ("", set())
    assert infer("Panelle Palermitane*", "Antipasti", set())[1] == {"farina di ceci","olio"}


def test_exposure_scenarios():
    from restaurant_scraper.recipes import exposure
    actual, stats, audit = reports([
        (1,"A","Pollo","Carne",9), (1,"A","Khao Man Kai","Carne",12),
        (2,"B","Khao Man Kai","Carne",11), (3,"C","Vino","Bevande",5),
        (4,"D","Pollo affumicato","Carne",9), (4,"D","Khao Man Kai","Carne",12)])
    _, origins, comp = comparison(audit, stats)
    detail, overview = exposure(actual, origins, comp)
    assert len(overview) == 8
    assert overview[0][-3:] == [1,0,0]
    assert overview[1][-3:] == [0,0,1]
    assert overview[2][-3:] == [0,0,0]
    assert overview[3][-3:] == [1,1,0]
    assert overview[5][3:] == [0]*11
    assert [4,"D","esteso","pollo",1,1,2,"da verificare",0] in detail
    for row in overview:
        assert sum(row[7:11]) == row[5]

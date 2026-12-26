from restaurant_scraper.ingredients import extract, reports


def test_translations():
    assert set(extract("Polpo e polipi / Octopus", "Pesce")) == {"polpo"}
    assert set(extract("Spada e gamberoni / swordfish and prawns", "Pesce")) == {"pesce spada", "gambero"}


def test_negative():
    assert not extract("Pizza senza mozzarella", "Pizze")
    assert not extract("Norma", "Primi")
    assert not extract("Limonata al limone", "Bevande")
    assert not extract("Melanzane alla sarda", "Contorni").get("sarda")


def test_uncertain_forms():
    for dish, item in [("Speck d’anatra","anatra"), ("Polpo**","polpo"),
                       ("Salmone affumicato","salmone"), ("Colatura di alici","alice")]:
        assert extract(dish, "Altro")[item][1] == "da verificare"


def test_reuse_within_restaurant():
    details, summary, audit = reports([
        (1,"A","Polpo / octopus","Pesce",None),
        (1,"A","Insalata di polpo","Antipasti",9),
        (2,"B","Polpo","Pesce",10),
        (3,"C","Norma","Primi",9),
        (4,"D","Vino","Bevande",5)])
    assert len(audit) == 4
    assert [r[3] for r in details] == [2,1]
    assert [r[-1] for r in details] == [0,1]
    assert [r[-2] for r in summary] == [100,0,None,None]

"""Conservative menu hypotheses, not actual recipes or allergen information."""
import re
from restaurant_scraper.ingredients import INDEX
from collections import Counter, defaultdict
from restaurant_scraper.categorization import normalize

PASTA = (r"(?:(?:pasta|spaghetti|spaghettoni|bucatini|tonnarelli|penne|rigatoni|"
         r"casarecce|caserecce|fusilli|maccarruni|paccheri|ravioli)(?: freschi)? )?"
         r"(?:(?:alla|all) )?")

# Partial templates. Full matching prevents substitutions and creative variants.
RULES = [
    ("Panelle", ("Antipasti",), "panelle(?: palermitane)?", "farina di ceci,olio"),
    ("Caponatina", ("Altro","Antipasti"), "caponatina siciliana", "melanzana,sedano,capperi,olive,cipolla"),
    ("Sarde a beccafico", ("Pesce","Antipasti"), "(?:sarde a beccafico|beccafico sardines)", "pangrattato,pinoli,uvetta"),
    ("Arancinetti", ("Primi","Antipasti"), "arancinetti(?: di mare)?", "riso,pangrattato"),
    ("Pesto trapanese", ("Primi",), "(?:busiate with trapanese pesto|pesto trapanese)", "pomodoro,mandorla,basilico,aglio,olio"),
    ("Gricia", ("Primi",), PASTA + "gricia", "guanciale,pecorino,pepe"),
    ("Puttanesca", ("Primi",), PASTA + "puttanesca(?: napoli)?", "pomodoro,olive,capperi,aglio"),
    ("Lasagne al ragù", ("Primi",), "lasagn[ae] (?:al ragu|alla romagnola)", "manzo,sedano,carota,cipolla,parmigiano"),
    ("Tagliatelle al ragù", ("Primi",), "tagliatelle al ragu", "manzo,sedano,carota,cipolla"),
    ("Risotto di mare", ("Primi",), "(?:risotto ai frutti di mare|seafood risotto)", "riso"),
    ("Scoglio", ("Primi",), "(?:linguine|paccheri|spaghetti) allo scoglio", "cozza,vongola,aglio"),
    ("Marinara", ("Pizze",), "(?:(?:la|pizza) )?marinara", "pomodoro,aglio,origano,olio"),
    ("Regina Margherita", ("Pizze",), "(?:regina margherita|margherita old style)", "pomodoro,mozzarella,basilico"),
    ("Calzone rosso", ("Pizze",), "calzone rosso", "pomodoro,mozzarella"),
    ("Focaccia bianca", ("Pizze",), "focaccia bianca", "farina,olio"),
    ("Diavola fritta", ("Pizze",), "pizza fritta diavola", "mozzarella,salame,olio"),
    ("Bruschetta", ("Antipasti",), "(?:bruschetta(?: 5 pz)?|le bruschette|doppia bruschetta)", "pane,olio,aglio"),
    ("Caesar salad", ("Antipasti",), "caesar salad", "lattuga,parmigiano,pane"),
    ("Greek salad", ("Antipasti",), "greek salad", "pomodoro,feta,olive,cetriolo,cipolla"),
    ("Cheesecake", ("Dolci",), "cheese ?cake", "formaggio fresco,biscotti,burro"),
    ("Crema catalana", ("Dolci",), "crema catalana", "latte,uovo,zucchero"),
    ("Churros", ("Dolci",), "churros", "farina,olio,zucchero"),
    ("Profiteroles", ("Dolci",), "profit{1,2}eroles?", "farina,uovo,burro,cioccolato"),
    ("Zabaione", ("Dolci",), "spuma allo zabaione", "uovo,zucchero"),
    ("Mochi", ("Dolci",), "mochi", "riso glutinoso"),
    ("Pad Thai", ("Primi",), "pad thai(?: phak sod)?", "noodles di riso,arachidi,tamarindo"),
    ("Pad Thai Kung", ("Primi",), "pad thai kung sod", "gambero,noodles di riso,arachidi,tamarindo"),
    ("Tom Kha Gai", ("Carne",), "tom kha (?:kai|gai)", "pollo,latte di cocco,galanga"),
    ("Tom Yum Kung", ("Pesce",), "tom yum (?:kung|gung)", "gambero,lime,lemongrass"),
    ("Khao Man Kai", ("Carne",), "khao man kai", "pollo,riso"),
    ("Kao Pad Kung", ("Pesce",), "kao pad kung", "riso,gambero,uovo"),
    ("Kai Pad King", ("Carne",), "kai pad king", "pollo,zenzero"),
    ("Kai Pad Medmamuang", ("Carne",), "kai pad medmamu[ao]ng", "pollo,anacardi"),
    ("Kao Na Kai", ("Carne",), "kao na kai", "pollo,riso"),
    ("Pad Krapao Muu", ("Carne",), "pad krapao muu sap", "suino,basilico,aglio"),
    ("Laab Muu", ("Carne",), "laab muu", "suino,lime"),
    ("Kao Pad Sapparod", ("Altro",), "kao pad sapparod", "riso,ananas"),
    ("Norma", ("Primi",), PASTA + "norma", "melanzana,pomodoro,ricotta salata,basilico"),
    ("Carbonara", ("Primi",), PASTA + "carbonara(?: classica)?", "guanciale,uovo,pecorino,pepe"),
    ("Amatriciana", ("Primi",), PASTA + "amatriciana", "guanciale,pomodoro,pecorino"),
    ("Cacio e pepe", ("Primi",), PASTA + "cacio e pepe(?: al tartufo)?", "pecorino,pepe"),
    ("Gnocchi alla sorrentina", ("Primi",), "gnocchi alla sorrentina", "pomodoro,mozzarella,basilico"),
    ("Pesto genovese", ("Primi",), "pesto (?:alla )?genovese", "basilico,pinoli,aglio,olio,parmigiano"),
    ("Aglio olio e peperoncino", ("Primi",), PASTA + "aglio (?:e )?olio e peperoncino", "aglio,olio,peperoncino"),
    ("Caprese", ("Antipasti","Contorni","Primi"), r"(?:insalata )?caprese(?: con (?:mozzarella di bufala|fiordilatte di sicilia pesto di basilico))?", "pomodoro,mozzarella,basilico"),
    ("Parmigiana", ("Antipasti","Contorni","Primi"), r"(?:la )?parmigiana(?: di melanzane| catanese)?", "melanzana,pomodoro,parmigiano"),
    ("Caponata", ("Antipasti","Contorni"), r"(?:sicilian )?caponata(?: (?:alla )?siciliana(?: tradizionale)?)?", "melanzana,sedano,capperi,olive,cipolla"),
    ("Margherita", ("Pizze",), r"(?:pizza )?margherita", "pomodoro,mozzarella,basilico"),
    ("Diavola", ("Pizze",), r"(?:pizza )?diavola", "pomodoro,mozzarella,salame"),
    ("Capricciosa", ("Pizze",), r"(?:pizza )?capricciosa", "pomodoro,mozzarella,prosciutto,funghi,carciofo"),
    ("Tiramisù", ("Dolci",), r"tiramisu(?: classico| nostra produzione)?", "mascarpone,uovo,caffe,savoiardi,cacao"),
    ("Cannolo", ("Dolci",), r"cannol[oi](?: siciliano)?(?: scomposto)?(?: (?:con|di) ricotta)?", "ricotta"),
    ("Cassata", ("Dolci",), "cassata siciliana", "ricotta,pan di spagna"),
]


def infer(dish, category, declared):
    if re.search(r"\b(senza|no|without|vegan\w*|free|vegetarian\w*)\b", normalize(dish)):
        return "", set()
    parts = [normalize(p) for p in dish.split("/")]
    parts[0] = re.sub(r"^\d+ (?=[a-z])", "", parts[0])
    # Only skip translations repeating the recipe name or in Cyrillic.
    for recipe, categories, pattern, ingredients in RULES:
        if category not in categories or not re.fullmatch(pattern, parts[0]):
            continue
        if any(re.search("[a-z]", p) and normalize(recipe) not in p for p in parts[1:]):
            continue
        return recipe, set(ingredients.split(",")) - set(declared)
    return "", set()


def comparison(audit, summary):
    counts = defaultdict(Counter)
    totals = Counter()
    extended = []
    for rid, name, dish, cat, explicit in audit:
        declared = set(explicit.split(", ")) if explicit else set()
        recipe, inferred = infer(dish, cat, declared)
        if declared or inferred:
            totals[rid] += 1
        for origin, labels in (("dichiarato", declared), ("inferito", inferred)):
            for label in labels:
                counts[rid, name, label][origin] += 1
        extended.append([rid, name, dish, cat, explicit, recipe, ", ".join(sorted(inferred))])
    details = []
    distinct = Counter()
    reused = Counter()
    for (rid, name, label), sources in sorted(counts.items()):
        n = sum(sources.values())
        distinct[rid] += 1
        reused[rid] += n >= 2
        details.append([rid, name, label, sources["dichiarato"], sources["inferito"], n])
    comparison_rows = []
    for rid, name, total, covered, _, known, repeated, *_ in summary:
        comparison_rows.append([rid, name, total, covered, totals[rid] - covered, totals[rid],
                                known, repeated, distinct[rid], reused[rid]])
    return extended, details, comparison_rows

# Assumptions only for the extended scenario. Unspecified storage forms stay unknown.


LEVELS = {label: level for label, _, level in INDEX.values()}
for level, labels in {
    "alta": "mascarpone latte feta",
    "media": "sedano cetriolo galanga lemongrass zenzero ananas",
    "bassa": "pinoli savoiardi caffe pangrattato uvetta riso origano farina biscotti zucchero arachidi anacardi",
    "da verificare": "peperoncino pane tamarindo",
}.items():
    for label in labels.split():
        LEVELS[label] = level
LEVELS.update({"ricotta salata": "da verificare", "pan di spagna": "da verificare",
               "farina di ceci": "bassa", "formaggio fresco": "alta", "riso glutinoso": "bassa",
               "latte di cocco": "da verificare", "noodles di riso": "da verificare"})


def exposure(observed, origins, comparison_rows):
    """One row per restaurant/ingredient/scenario. Never downgrade an uncertain observation."""
    levels = {(r[0], r[2]): r[6] for r in observed}
    detail, summary = [], []
    counters = defaultdict(Counter)
    for rid, name, label, explicit, inferred, total in origins:
        for scenario, n in (("osservato", explicit), ("esteso", total)):
            if not n:
                continue
            extra = n - explicit
            level = levels[rid, label] if explicit else LEVELS[label]
            if extra and level != LEVELS[label]:
                level = "da verificare"
            flag = int(n == 1 and level == "alta")
            detail.append([rid, name, scenario, label, explicit, extra, n, level, flag])
            stats = counters[rid, scenario]
            stats[level] += 1
            stats["singoli_alta"] += flag
            stats["solo_inferiti_alta"] += flag and not explicit
            stats["riuso_potenziale"] += int(bool(extra and explicit == 1 and levels[rid,label] == "alta"))
    for rid, name, total, covered, _, combined, known, repeated, distinct, reused in comparison_rows:
        for scenario, coverage, count, reuse in (("osservato", covered, known, repeated),
                                                 ("esteso", combined, distinct, reused)):
            stats = counters[rid, scenario]
            summary.append([rid, name, scenario, total, coverage, count, reuse,
                            *[stats[k] for k in ("alta","media","bassa","da verificare",
                                                 "singoli_alta","solo_inferiti_alta","riuso_potenziale")]])
    return detail, summary

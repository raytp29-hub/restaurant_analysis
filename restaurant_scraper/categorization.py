"""
Menu item categorization.

Given a dish_name, returns one of:
Pizze, Primi, Dolci, Bevande, Pesce, Carne, Antipasti, Contorni, Altro.

Priority order matters: for example "pizza al tonno" is a pizza (not fish),
and "spaghetti alle vongole" is a primo (not fish). The first category whose
keyword list (or whole-word pattern) matches wins.

v2 (ottobre 2026):
- normalize() toglie anche gli accenti (caffé/caffè -> caffe, moët -> moet),
  e le keyword passano dalla stessa normalize(), così non serve scriverle due volte.
- WORD_PATTERNS: regole a parola intera (regex) per le parole corte che come
  sottostringa creerebbero falsi positivi (rum -> crumble, sarde -> Sardegna,
  spina -> spinaci, doc -> "DOC style").
- Nuove keyword per vini, birre, distillati, cocktail, crostacei, sushi,
  piatti thai (per proteina) e qualche piatto rimasto in Altro.
"""
import re
import unicodedata
from typing import Optional

# Ordered by priority: first match wins.
# Keywords are matched case-insensitive and accent-insensitive as substrings
# on the normalized dish name.
CATEGORIES = [
    ("Pizze", [
        "pizza", "margherita", "marinara", "capricciosa",
        "diavola", "quattro stagioni", "quattro formaggi", "calzone",
        "sfincione", "boscaiola", "prosciutto e funghi",
        "salsiccia e friarielli", "focaccia",
    ]),
    ("Primi", [
        "spaghetti", "pasta", "risotto", "risotti", "tagliatelle", "linguine",
        "penne", "rigatoni", "gnocchi", "lasagne", "lasagna", "ravioli",
        "tortelli", "cannelloni", "orecchiette", "malloreddus", "paccheri",
        "bucatini", "fettuccine", "pappardelle", "fusilli", "farfalle", "ziti",
        "trofie", "cavatelli", "casarecce", "trenette", "conchiglie",
        "maccheroni", "vermicelli", "carbonara", "amatriciana", "cacio e pepe",
        "arrabbiata", "aglio e olio", "aglio olio", "pesto", "bolognese",
        "ragu", "ragu'", "ragù", "arancin", "cous cous", "couscous",
        "minestra", "zuppa", "risi e bisi", "spaghettoni",
        "pasta al forno", "pastasciutta",
        # piatti siciliani + cucina asiatica (thai/noodles)
        "norma", "keng", "wunsen", "noodles", "pad thai", "pad see", "phad",
        # v2: forme al singolare/varianti che prima finivano in Altro
        "spaghett", "tagliatell", "tagliolini", "maccheron", "maccarruni",
        "caserecce", "calamarata", "culurgiones", "minestrone", "zuppe",
        "passato di", "borsch", "udon", "kuei tiao", "gricia", "puttanesca",
    ]),
    ("Dolci", [
        "dolce", "dolci", "tiramis", "cannolo", "cannoli", "gelato",
        "cassata", "torta", "dessert", "semifreddo", "cheesecake",
        "panna cotta", "mousse", "sorbetto", "granita", "sfogliatella",
        "cassatelle", "biscotti", "biscotto", "crostata", "cioccolato",
        "profiterole", "bigne", "bignè", "baba", "babà", "millefoglie",
        "creme brulee", "creme brûlée", "affogato", "brownie",
        "budino", "zabaione", "zeppole", "zuccotto",
        # v2
        "gelati", "profiterol", "profitterole", "cheese cake", "crema catalana",
        "churros", "mochi", "macedonia", "tagliata di frutta",
        "frutta di stagione", "frutta fresca", "cuore caldo", "sticky rice",
        "sorbet",
    ]),
    ("Antipasti", [
        "antipast", "bruschett", "carpaccio", "insalata",
        "caprese", "tagliere", "salumi", "formaggi", "mozzarella",
        "burrata", "prosciutto", "mortadella", "culatello", "salame",
        "pancetta", "pate", "paté", "supplì", "suppli", "crocchett",
        "affettati", "focaccina", "sfincionello",
        # tipici siciliani + inglese
        "caponata", "primosale", "salad",
        # v2: salumi, formaggi e street food
        "insalatona", "bresaola", "speck", "san daniele", "parma ham",
        "culaccia", "capicollo", "ventricina", "pecorino", "parmigiano reggiano",
        "salo lardo",
        "panelle", "panella", "spring roll", "edamame",
    ]),
    ("Pesce", [
        "pesce", "tonno", "spigola", "orata", "gamber", "calamaro",
        "calamari", "polpo", "polpetti", "polipo", "branzino",
        "cozze", "vongole", "ostriche", "salmone", "ricciola",
        "sarda", "sardin", "alici", "acciughe", "seppie", "seppia",
        "moscardini", "scampi", "sgombro", "ricci di mare", "totani",
        "baccal", "stoccafisso", "frutti di mare", "frittura di paranza",
        "fritto misto", "crudo di", "sushi", "sashimi",
        "tartare di tonno", "tartare di salmone", "pescato",
        # inglese
        "salmon", "tuna",
        # v2: crostacei e frutti di mare
        "crostace", "aragost", "astice", "cicale", "capesant", "cappesant",
        "telline", "ricci", "plateau", "caviale", "mazara", "paranza",
        # v2: altri pesci e fritture di mare
        "pesci", "cernia", "dentice", "triglia", "merluzzo", "pescatrice",
        "spada", "di mare", "fritturina", "frittura mista", "fritture",
        # v2: sushi
        "uramaki", "hosomaki", "nigiri", "gunkan", "temaki", "maguro",
        # v2: inglese
        "fish", "seafood", "swordfish", "squid", "prawn", "shrimp", "mussel",
        "lobster", "crab", "mackerel", "anchov", "octopus", "oyster",
        "mixed fry", "fried fish",
    ]),
    ("Carne", [
        "carne", "bistecca", "tagliata", "filetto", "costata",
        "pollo", "maiale", "agnello", "cinghiale", "coniglio",
        "salsiccia", "salsicce", "hamburger", "burger", "wurstel",
        "tacchino", "anatra", "cotoletta", "milanese", "arrosto",
        "stinco", "brasato", "manzo", "vitello", "ossobuco",
        "involtini", "polpett", "spezzatino", "grigliata di carne",
        "carre", "carrè", "porchetta",
        # inglese
        "chicken", "beef", "pork",
        # v2
        "angus", "fassona", "scottona", "maialino", "suino", "cavallo",
        "tomahawk", "fiorentina", "pastrami", "costine", "scaloppin",
        "cuberoll", "entrecote", "lonza", "vitellin", "hamburgher",
        "duck", "horse", "sausage", "cutlet", "nuggets",
        "grilled steak", "breaded steak",
    ]),
    ("Bevande", [
        "vino", "birra", "bevanda", "bevande", "acqua",
        "caffe", "caffè", "cappuccino", "spritz", "cocktail",
        "mojito", "aperol", "americano", "negroni", "gin tonic",
        "prosecco", "champagne", "limoncello", "amaro", "grappa",
        "coca cola", "coca-cola", "fanta", "sprite", "aranciata",
        "succo", "spremuta", "espresso", "corretto", "chinotto",
        "aperitivo", "digestivo",
        # vini siciliani e cantine (dal dataset)
        "etna", "d'avola", "d avola", "davola", "grillo",
        "brut", "spumante", "planeta", "tasca", "feudi", "rallo",
        "gambino", "eccher", "mirantur", "talee", "serafica",
        "donnafugata", "d'almerita", "d almerita", "dalmerita",
        # inglese
        "wine", "bottle", "water",
        # v2: vini (vitigni, denominazioni, etichette ricorrenti)
        "chardonnay", "cabernet", "sauvignon", "syrah", "merlot", "pinot",
        "nebbiolo", "barbera", "barolo", "barbaresco", "brunello",
        "montalcino", "bolgheri superiore", "primitivo", "aglianico",
        "frappato", "nerello", "cerasuolo", "inzolia", "insolia",
        "catarratto", "zibibbo", "moscato", "passito", "malvasia",
        "grenache", "chateauneuf", "rhone", "valpolicella", "ripasso",
        "valdobbiadene", "franciacorta", "rosato", "cuvee", "vendemmia",
        "terre siciliane", "ornellaia", "perignon", "moet", "bellavista",
        "ca del bosco", "regaleali", "tenuta", "firriato", "mionetto",
        "carpene", "mateus", "az agricola",
        # v2: birre
        "birre", "ichnusa", "moretti", "tennent", "leffe", "erdinger",
        "nastro azzurro", "poretti", "staropramen", "delirium", "heineken",
        "cristalli di sale", "luppoli",
        # v2: distillati, amari, liquori
        "whisky", "whiskey", "bourbon", "scotch", "single malt", "cognac",
        "armagnac", "brandy", "vodka", "tequila", "mezcal", "zacapa",
        "macallan", "lagavulin", "laphroaig", "talisker", "glenmorangie",
        "jameson", "jack daniel", "ballantine", "ballentine", "red label",
        "four roses", "maker s mark", "wild turkey", "southern comfort",
        "grey goose", "hennessy", "martell", "drambuie", "baileys",
        "jagermeister", "sambuca", "averna", "braulio", "montenegro",
        "fernet", "unicum", "ramazzotti", "liquor", "distillati",
        "rosoli", "grappe",
        # v2: cocktail e analcolici
        "margarita", "daiquiri", "caipiroska", "caipirinha", "capirinha",
        "cuba libre", "pina colada", "cosmopolitan", "manhattan",
        "long island", "screwdriver", "sex on the beach", "shirley temple",
        "roy rogers", "mixology", "ice tea", "iced tea", "hot tea",
        "coffee", "deca", "frullato", "frappe", "succhi", "bibite", "bibita",
        "soft drink", "lemonsoda", "lemon soda", "limonata", "gassosa",
        "crodino", "campari", "redbull", "red bull", "camomilla", "infusi",
        "tisana", "cioccolata calda", "minerale", "no alcol",
    ]),
    ("Contorni", [
        "patate", "fritte", "verdure", "spinaci", "broccoli", "melanzan",
        "peperoni", "funghi trifolati", "carciofi", "zucchin",
        "fagioli", "contorno", "puree", "purè", "asparagi", "rucola",
        # tipici siciliani + thai
        "parmigiana", "phak",
        # v2
        "patatine", "patatas", "potatoes", "french fries", "chips",
        "grilled vegetables", "aubergine", "roasted peppers", "rosti",
    ]),
]

# v2: regole a parola intera (regex sul nome normalizzato). Servono per le
# parole corte che come sottostringa catturerebbero altro.
WORD_PATTERNS = {
    "Antipasti": [
        r"^crudo\b(?! di)",           # "Crudo siciliano" = prosciutto; non "gambero crudo"
        r"^lardo\b",                  # "Lardo di colonnata"; non "cernia ... e lardo"
    ],
    "Pesce": [
        r"\bcrudi\b",                 # selezione/plateau di crudi
        r"\bsarde\b",                 # ma non "Sardegna"
        r"\bebi\b",                   # gambero nel sushi
        r"\broll\b",                  # sushi roll (gli spring roll sono già Antipasti)
        r"\bpoke\b",
        r"\bpezzi\b",                 # box sushi "32 pezzi"
        r"\b(kung|gung|goong|pla|plaa|talay)\b",   # thai: gambero, pesce, mare
    ],
    "Carne": [
        r"\b(muu|moo|kai|gai|nua)\b",              # thai: maiale, pollo, manzo
        r"\bwings?\b",
    ],
    "Bevande": [
        r"(?<!maionese )\bdocg?\b(?! style)",   # DOC/DOCG, ma non "DOC style" / "maionese DOC"
        r"\bigt\b",
        r"\b\d+\s?(cl|ml|lt)\b",      # 33cl, 75 cl, 175ml
        r"\b(rum|ron|gin|ale|ipa)\b",
        r"\b(amari|amaru|amara)\b",
        r"\b(spina|corona|messina|ceres|peroni|cynar|calice|bottiglia|drink|drinks)\b",
        r"\b(mule|sour|fizz|martini)\b",
        r"(?<!villa )\bbellini\b",    # cocktail, ma non la pizza "Villa Bellini"
        r"\b(te|the|tea|latte)\b",
    ],
}

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_WS_RE = re.compile(r"\s+")


def normalize(name: Optional[str]) -> str:
    """Lowercase, strip accents, replace punctuation with spaces, collapse whitespace."""
    if not name:
        return ""
    n = unicodedata.normalize("NFKD", name.lower())
    n = "".join(c for c in n if not unicodedata.combining(c))
    n = _PUNCT_RE.sub(" ", n)
    n = _WS_RE.sub(" ", n).strip()
    return n


# Keyword e regex preparate una volta sola, con la stessa normalize() dei nomi.
_RULES = [
    (
        category,
        [normalize(kw) for kw in keywords],
        [re.compile(p) for p in WORD_PATTERNS.get(category, [])],
    )
    for category, keywords in CATEGORIES
]


def categorize(dish_name: Optional[str]) -> str:
    """
    Return the category label for a dish based on its name.

    Uses a priority-ordered list of categories: the first category with a
    keyword appearing as a substring of the normalized name, or a whole-word
    pattern matching it, wins. Fallback is "Altro".
    """
    n = normalize(dish_name)
    if not n:
        return "Altro"
    for category, keywords, patterns in _RULES:
        if any(kw in n for kw in keywords):
            return category
        if any(p.search(n) for p in patterns):
            return category
    return "Altro"
"""Ingredients written in a dish name (Italian or English).

Only literal mentions count: no recipe is inferred, so "Norma" or "Zuppa di
pesce" return nothing. Always report the coverage next to any result.
"""
import re

from restaurant_scraper.categorization import normalize

# family -> {label: words that identify it, already normalized}
INGREDIENTS = {
    "Fish and seafood": {
        "Prawn": "gambero gamberi gamberetto gamberetti gamberone gamberoni shrimp shrimps prawn prawns",
        "Tuna": "tonno tuna",
        "Salmon": "salmone salmon",
        "Swordfish": "spada swordfish",
        "Octopus": "polpo polpi polipo polipi octopus",
        "Squid": "calamaro calamari squid",
        "Cuttlefish": "seppia seppie cuttlefish",
        "Mussel": "cozza cozze mussels",
        "Clam": "vongola vongole clams",
        "Oyster": "ostrica ostriche oysters",
        "Scallop": "capasanta capesante cappasanta cappesante scallops",
        "Lobster": "astice astici aragosta aragoste lobster",
        "Scampi": "scampo scampi",
        "Crab": "granchio crab",
        "Sea urchin": "ricci",
        "Anchovy": "alice alici acciuga acciughe anchovy anchovies",
        "Sardine": "sarda sarde sardines",
        "Sea bass": "spigola branzino seabass",
        "Sea bream": "orata",
        "Grouper": "cernia",
        "Amberjack": "ricciola",
        "Red mullet": "triglia triglie",
        "Cod": "merluzzo baccala",
    },
    "Meat": {
        "Beef": "manzo angus scottona beef",
        "Veal": "vitello veal",
        "Pork": "suino maiale maialino pork",
        "Chicken": "pollo chicken",
        "Horse": "cavallo horse",
        "Lamb": "agnello lamb",
        "Duck": "anatra duck",
        "Rabbit": "coniglio rabbit",
        "Turkey": "tacchino turkey",
        "Wild boar": "cinghiale",
        "Sausage": "salsiccia salsicce sausage",
        "Bresaola": "bresaola",
        "Prosciutto": "prosciutto",
        "Speck": "speck",
        "Mortadella": "mortadella",
        "Salami": "salame",
        "Pancetta and bacon": "pancetta bacon",
        "Guanciale": "guanciale",
        "Lardo": "lardo",
    },
    "Dairy and eggs": {
        "Mozzarella": "mozzarella fiordilatte",
        "Burrata": "burrata",
        "Stracciatella": "stracciatella",
        "Ricotta": "ricotta",
        "Primosale": "primosale",
        "Mascarpone": "mascarpone",
        "Cream": "panna",
        "Butter": "burro butter",
        "Grana and Parmesan": "grana parmigiano parmesan",
        "Pecorino": "pecorino",
        "Provola": "provola",
        "Cheddar": "cheddar",
        "Cream cheese": "philadelphia",
        "Egg": "uovo uova egg eggs",
    },
    "Vegetables and fruit": {
        "Potato": "patata patate patatine potato potatoes",
        "Tomato": "pomodoro pomodori pomodorino pomodorini datterino datterini tomato tomatoes",
        "Aubergine": "melanzana melanzane eggplant aubergine",
        "Courgette": "zucchina zucchine zucchini",
        "Pepper (vegetable)": "peperone peperoni",
        "Rocket": "rucola rocket arugula",
        "Spinach": "spinaci spinach",
        "Lettuce": "lattuga",
        "Asparagus": "asparago asparagi",
        "Artichoke": "carciofo carciofi artichokes",
        "Broccoli": "broccoli",
        "Cabbage": "cavolo",
        "Pumpkin": "zucca",
        "Carrot": "carota carote",
        "Fennel": "finocchio finocchi",
        "Celery": "sedano",
        "Mushroom": "funghi fungo mushrooms porcini porcino",
        "Truffle": "tartufo truffle",
        "Onion": "cipolla cipolle onion",
        "Garlic": "aglio garlic",
        "Basil": "basilico basil",
        "Olive": "olive",
        "Caper": "capperi",
        "Lemon": "limone limoni lemon",
        "Orange": "arancia arance orange",
        "Lime": "lime",
        "Mango": "mango",
        "Avocado": "avocado",
        "Strawberry": "fragola fragole",
        "Pear": "pera pere",
        "Apple": "mela mele",
        "Pomegranate": "melograno",
    },
    "Nuts and pantry": {
        "Pistachio": "pistacchio pistacchi pistachio pistachios",
        "Almond": "mandorla mandorle almonds",
        "Hazelnut": "nocciola nocciole",
        "Walnut": "noce noci walnuts",
        "Pine nut": "pinoli pinolo",
        "Chocolate": "cioccolato chocolate",
        "Coffee": "caffe coffee",
        "Honey": "miele honey",
        "Oil": "olio oil",
        "Black pepper": "pepe",
        "Chilli": "peperoncino peperoncini",
        "Saffron": "zafferano",
        "Sesame": "sesamo sesame",
    },
}

_INDEX = {
    word: (label, family)
    for family, group in INGREDIENTS.items()
    for label, words in group.items()
    for word in words.split()
}

# Phrases whose words would be read as another ingredient.
_IGNORE = re.compile(
    r"\b(?:sweet potato(?:es)?|patat[ae] dolc[ei]|patat[ae] american[ae]"
    r"|noce moscata|noc[ei] di (?:capesante|cappesante|vitello|manzo)"
    r"|nero di seppi[ae]|alla sarda"
    r"|(?:senza|without|no) (?:il |la |le |i |l )?\w+)\b"
)
# "stracciatella" is also a gelato flavour.
_NOT_IN_DESSERTS = {"stracciatella"}


def extract(dish_name, category=None):
    """Return {ingredient: family} for the ingredients named in the dish."""
    if category == "Bevande":
        return {}
    words = _IGNORE.sub(" ", normalize(dish_name)).split()
    return {
        _INDEX[word][0]: _INDEX[word][1]
        for word in words
        if word in _INDEX and not (category == "Dolci" and word in _NOT_IN_DESSERTS)
    }


def ingredient_rows(items):
    """One row per dish and ingredient, from (id, dish_name, category) tuples.

    dish_key lets the report count a dish listed twice in a menu only once.
    """
    return [
        {"menu_item_id": item_id, "ingredient": label, "family": family,
         "dish_key": normalize(name)}
        for item_id, name, category in items
        for label, family in sorted(extract(name, category).items())
    ]

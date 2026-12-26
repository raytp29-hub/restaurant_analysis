"""Textual ingredient mentions. Exposure is a screening assumption for fresh purchases."""
import re
from collections import defaultdict
from restaurant_scraper.categorization import normalize

# First token in each group is the display name. No recipe inference.
GROUPS = {
    ("ingredienti di ricetta", "da verificare"): "peperoncino peperoncini|pinoli pinolo|sedano|savoiardi savoiardo|caffe coffee",
    ("mare", "alta"): """astice astici|aragosta aragoste|gambero gamberi gamberetto gamberetti gamberone gamberoni shrimp shrimps prawn prawns|scampo scampi|calamaro calamari squid|polpo polpi polipo polipi octopus|tonno tuna|salmone salmon|spada swordfish|vongola vongole clams|cozza cozze mussels|ostrica ostriche oysters|seppia seppie|spigola branzino seabass|cernia|ricciola|orata|sarda sarde|alice alici acciughe acciuga|ricci|triglia triglie|merluzzo|granchio crab|capasanta capesante scallops""",
    ("carne", "alta"): """pollo chicken|vitello veal|manzo angus scottona beef|suino maiale maialino pork|agnello lamb|cavallo horse|coniglio rabbit|anatra duck|cinghiale|salsiccia salsicce|tacchino""",
    ("latticini", "alta"): "mozzarella fiordilatte|burrata|ricotta|panna|mascarpone|primosale|stracciatella",
    ("verdure", "alta"): "rucola rocket arugula|basilico basil|spinaci spinach|lattuga|asparago asparagi",
    ("ortofrutta", "media"): """carciofo carciofi artichokes|melanzana melanzane eggplant aubergine|zucchina zucchine zucchini|patata patate patatine potato potatoes|pomodoro pomodori pomodorino pomodorini datterino datterini tomato tomatoes|cipolla cipolle onion|aglio garlic|limone limoni lemon|arancia arance orange|lime|mango|avocado|zucca|peperone peperoni|cavolo|broccoli|fragola fragole|pera pere|mela mele|melograno|carota carote|finocchio finocchi""",
    ("dispensa", "bassa"): "pistacchio pistacchi pistachio pistachios|nocciola nocciole|noce noci walnuts|mandorla mandorle almonds|cioccolato chocolate|miele honey|pepe|olio oil|sesamo sesame|cacao|zafferano",
    ("forma variabile", "da verificare"): "funghi fungo mushrooms|porcini porcino|tartufo truffle|baccala|olive|capperi|uovo uova egg eggs|burro butter|pecorino|parmigiano parmesan|grana|cheddar|provola|philadelphia|guanciale|pancetta|bacon|speck|mortadella|prosciutto|bresaola|salame|lardo",
}
INDEX = {}
for (family, level), groups in GROUPS.items():
    for group in groups.split("|"):
        label = group.split()[0]
        for alias in group.split():
            INDEX[alias] = ("pesce spada" if label == "spada" else label, family, level)

PROCESS = re.compile(r"\b(affumicat\w*|smoked|salat\w*|surgelat\w*|congelat\w*|frozen|essiccat\w*|secch[ioe]|sottolio|sott olio|in scatola|stagionat\w*|speck|prosciutto|bresaola|bottarga|nero di seppi[ae]|colatura di|pesto|uova di)\b")


def extract(dish, category):
    if category == "Bevande":
        return {}
    text = normalize(dish)
    text = re.sub(r"\b(senza|without|no) (?:il |la |le |i )?\w+", "", text)
    text = re.sub(r"\b(olio di oliva|olio extra vergine di oliva|di grana fine)\b", " ", text)
    found = {}
    if "pan di spagna" in text:
        found["pan di spagna"] = "pasticceria", "da verificare"
    if "ricotta salata" in text:
        found["ricotta salata"] = "latticini", "da verificare"
        text = text.replace("ricotta salata", "")
    for word in text.split():
        if word not in INDEX:
            continue
        label, family, level = INDEX[word]
        if category == "Dolci" and word in ("stracciatella", "sarda", "ricci"):
            continue
        if word == "sarda" and "alla sarda" in text:
            continue
        if label == "suino" and "salsiccia" in text and "di maiale" in text:
            continue
        if level == "alta" and ("*" in dish or PROCESS.search(text)):
            level = "da verificare"
        found[label] = family, level
    return found


def reports(rows):
    counts = defaultdict(lambda: [0, 0])
    mentions = defaultdict(list)
    audit = []
    for rid, name, dish, cat, price in rows:
        key = rid, name
        stats = counts[key]
        if cat == "Bevande":
            continue
        found = extract(dish, cat)
        stats[0] += 1
        stats[1] += bool(found)
        audit.append([rid, name, dish, cat, ", ".join(sorted(found))])
        for label, (family, level) in found.items():
            mentions[rid, name, label, family].append((dish.strip(), level))
    details = []
    for (rid, name, label, family), items in sorted(mentions.items()):
        levels = {v for _, v in items}
        level = next(iter(levels)) if len(levels) == 1 else "da verificare"
        details.append([rid, name, label, len(items), " | ".join(d for d, _ in items),
                        family, level, int(len(items) == 1 and level == "alta")])
    summary = []
    for (rid, name), (total, covered) in counts.items():
        local = [r for r in details if r[0] == rid]
        reused = sum(r[3] > 1 for r in local)
        summary.append([rid, name, total, covered, round(100*covered/total, 1) if total else None,
                        len(local), reused, round(100*reused/len(local), 1) if local else None,
                        sum(r[-1] for r in local)])
    return details, summary, audit

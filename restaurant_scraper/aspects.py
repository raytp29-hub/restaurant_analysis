"""Clause-local aspect and dish sentiment. A missing opinion is not neutral."""
from collections import defaultdict
import re

from restaurant_scraper.categorization import normalize
from restaurant_scraper.recipes import RULES, infer
from restaurant_scraper.sentiment import POSITIVE, NEGATIVE

TOPICS = {
    "Cibo": "cibo cucina piatto piatti pizza pizze pasta pesce carne dolce dolci sapore ingredienti food dish dishes meal fish meat dessert taste",
    "Servizio": "servizio personale camerieri cameriere cameriera attesa staff service waiter waitress servers wait",
    "Prezzo": "prezzo prezzi conto costo costi spesa price prices pricing bill value cost",
    "Ambiente": "ambiente atmosfera arredamento sala locale terrazza vista location ambience ambiance atmosphere decor terrace view",
}
TOPIC = {w: name for name, words in TOPICS.items() for w in words.split()}
GOOD = POSITIVE | set("ottime eccezionale eccellenti freschissimo fresca fresco gustoso gustosa squisita squisito accogliente gentili cordiale veloce rapido rapida onesto onesti giusto giusti conveniente piacevole bella bello fresh tasty impeccabile fast quick attentive helpful fair reasonable affordable cozy lovely beautiful superb".split())
BAD = NEGATIVE | set("lenti lenta cara cari care costoso costosa eccessivo eccessivi alto alti salato salata insipido insipida immangiabile rumoroso rumorosa sporco sporca caotico scortesi lunghissima caro overpriced expensive high noisy dirty tasteless cold bland unfriendly".split())
DIRECT = {
    **dict.fromkeys("cari caro cara care overpriced expensive affordable conveniente costoso costosa".split(), "Prezzo"),
    **dict.fromkeys("rumoroso rumorosa noisy".split(), "Ambiente"),
    **dict.fromkeys("scortesi scortese rude".split(), "Servizio"),
}
CLAUSE = re.compile(r"[.!?;,\n]+|\b(?:ma|pero|però|invece|but|however|although)\b", re.I)
NEGATORS = {"non", "not", "never", "mai", "isn", "wasn", "weren", "didn"}
RECIPE_NAMES = {normalize(r[0]):r[0] for r in RULES}
ALIASES = {"pasta alla norma":"Norma","spaghetti alla carbonara":"Carbonara",
           "pizza margherita":"Margherita","cannoli":"Cannolo","tom kha kai":"Tom Kha Gai"}


class Menu:
    def __init__(self, rows):
        self.by_name = defaultdict(set)
        self.recipes = {}
        self.names = {}
        for mid, dish, category in rows:
            if category == "Bevande":
                continue
            self.names[mid] = dish
            recipe = infer(dish, category, set())[0]
            key = normalize(dish.split("/")[0])
            self.recipes[mid] = recipe
            # Avoid matching standalone generic names such as "Special" or "Casa".
            if key and (recipe or len(key.split()) >= 2):
                self.by_name[key].add(mid)
            if recipe:
                self.by_name[normalize(recipe)].add(mid)
        for alias, recipe in ALIASES.items():
            self.by_name[alias].update(self.by_name.get(normalize(recipe), ()))
        self.protected = {}
        for mid, dish in self.names.items():
            raw = dish.split("/")[0].strip().casefold()
            key = normalize(raw)
            if key in self.by_name and re.search(r"[.!?;,]|\b(?:è|ma|but)\b",raw):
                self.protected[raw] = key
        self.lookup = defaultdict(list)
        for phrase in sorted(set(self.by_name) | set(RECIPE_NAMES),key=lambda p:-len(p.split())):
            self.lookup[phrase.split()[0]].append(phrase.split())

    def targets(self, words):
        i = 0
        while i < len(words):
            for phrase in self.lookup.get(words[i], ()):
                end = i+len(phrase)
                if words[i:end] != phrase:
                    continue
                key = " ".join(phrase)
                if key == "norma" and i and words[i-1] in ("di","nella","fuori"):
                    continue
                if key == "carbonara" and words[end:end+2] == ["di","mare"]:
                    continue
                ids = self.by_name.get(key, set())
                mid = next(iter(ids)) if len(ids)==1 else None
                recipe = RECIPE_NAMES.get(key) or ALIASES.get(key) or self.recipes.get(mid,"")
                label = self.names[mid] if mid is not None else recipe or key
                origin = "menu" if mid is not None else ("ambiguo" if ids else "solo ricetta")
                yield i,end,("piatto",label,mid,recipe,origin)
                i = end
                break
            else:
                if words[i] in TOPIC:
                    yield i,i+1,("aspetto",TOPIC[words[i]])
                i += 1


def analyze(text, menu):
    votes = defaultdict(set)
    # Preserve complete menu titles containing punctuation before clause splitting.
    text = text.casefold()
    placeholders = {}
    for raw in sorted(menu.protected, key=len, reverse=True):
        if raw in text:
            token = f"menuname{len(placeholders)}token"
            text = text.replace(raw, token)
            placeholders[token] = menu.protected[raw]
    for clause in CLAUSE.split(text):
        words = normalize(re.sub(r"\bè\b", "essere", clause, flags=re.I)).split()
        words = [part for w in words for part in placeholders.get(w,w).split()]
        targets = list(menu.targets(words))
        for _,_,target in targets:
            votes[target]
        for i,word in enumerate(words):
            if word not in GOOD and word not in BAD:
                continue
            left = words[max(0,i-3):i]
            boundary = max((j+1 for j,w in enumerate(left) if w in ("e","and","o","or")), default=0)
            negative = bool(NEGATORS.intersection(left[boundary:]))
            val = int((word in GOOD) != negative)
            if word in DIRECT:
                votes["aspetto",DIRECT[word]].add(val)
                continue
            nearby = []
            for start,end,target in targets:
                lo,hi = sorted((i, start if i<start else end-1))
                if hi-lo>4 or any(w in ("e","and") for w in words[lo+1:hi]):
                    continue
                nearby.append((hi-lo,target))
            if nearby:
                best = min(d for d,_ in nearby)
                winners = {target for d,target in nearby if d == best}
                if len(winners)==1:
                    votes[winners.pop()].add(val)
    for target,values in list(votes.items()):
        if target[0]=="piatto":
            votes["aspetto","Cibo"].update(values)
    return {k: ("misto" if len(v)>1 else "positivo" if 1 in v else "negativo" if 0 in v else "non valutato")
            for k,v in votes.items()}

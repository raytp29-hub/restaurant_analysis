import re

POSITIVE = set("ottimo ottima ottimi ottime buono buona buoni buone eccellente eccellenti fantastico fantastica delizioso deliziosa gentile gentili perfetto perfetta consigliato consigliatissimo great excellent amazing delicious wonderful perfect love good friendly".split())
NEGATIVE = set("pessimo pessima pessimi pessime scarso scarsa lento lenta freddo fredda deludente terribile scortese mediocre caro cara bad terrible awful poor disappointing worst horrible slow rude".split())


def calculate_sentiment(text):
    tokens = re.findall(r"\w+|[.!?,;]", (text or "").casefold())
    votes = []
    for i, word in enumerate(tokens):
        if word in POSITIVE or word in NEGATIVE:
            positive = word in POSITIVE
            if i and tokens[i-1] in ("not","non","mai","never"):
                positive = not positive
            votes.append(positive)
    return sum(votes)/len(votes) if votes else None

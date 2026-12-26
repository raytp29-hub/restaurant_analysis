"""Load structured TripAdvisor review feeds. Preview by default."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from sqlalchemy import text
from scripts.calculate_sentiment import calculate_sentiment


def listing(url):
    parsed = urlsplit(url or "")
    host = parsed.hostname or ""
    if not any(host == d or host.endswith("." + d) for d in ("tripadvisor.com","tripadvisor.it")):
        return None
    match = re.search(r"-d(\d+)-",parsed.path)
    return match[1] if match else None


def key(rid, body):
    return rid, " ".join(body.split()).casefold()


def load(conn, feed, apply=False):
    if not isinstance(feed,list):
        raise ValueError("Expected a JSON array")
    if conn.dialect.name == "postgresql":
        if apply:
            conn.execute(text("SET LOCAL lock_timeout='5s'"))
            conn.execute(text("LOCK TABLE reviews IN SHARE ROW EXCLUSIVE MODE"))
        else:
            conn.execute(text("SET TRANSACTION READ ONLY"))
    index=defaultdict(set)
    for rid,url in conn.execute(text("SELECT id,source_url FROM restaurants")):
        if listing(url):
            index[listing(url)].add(rid)
    seen={key(rid,body) for rid,body in conn.execute(text(
        "SELECT restaurant_id, review_text FROM reviews WHERE lower(source)='tripadvisor' AND review_text IS NOT NULL"))}
    stats=Counter()
    pending=[]
    for item in feed:
        if not isinstance(item,dict) or not item.get("reviews"):
            continue
        ids=index.get(listing(item.get("source_url")),set())
        for review in item["reviews"]:
            stats["received"]+=1
            if len(ids)!=1:
                stats["unmatched"]+=1
                continue
            rid=next(iter(ids))
            body=review.get("text") if isinstance(review,dict) else None
            if not isinstance(body,str) or not body.strip():
                stats["invalid"]+=1
                continue
            identity=key(rid,body)
            if identity in seen:
                stats["duplicates"]+=1
                continue
            try:
                published=date.fromisoformat(str(review["date"])[:10]) if review.get("date") else None
            except ValueError:
                stats["invalid"]+=1
                continue
            seen.add(identity)
            score=calculate_sentiment(body)
            pending.append(dict(rid=rid,body=body.strip(),published=published.isoformat() if published else None,score=score))
            stats["scored"]+=score is not None
    if pending and apply:
        conn.execute(text("""INSERT INTO reviews
          (restaurant_id, review_text, review_date, sentiment_score, source)
          VALUES (:rid,:body,:published,:score,'tripadvisor')"""),pending)
    stats["inserted" if apply else "would_insert"]=len(pending)
    return dict(stats)


if __name__=="__main__":
    from restaurant_scraper.database.connection import engine
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed",type=Path)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    with engine.begin() as conn:
        result=load(conn,json.loads(args.feed.read_text(encoding="utf-8-sig")),args.apply)
    print(result)

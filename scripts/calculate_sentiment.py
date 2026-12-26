"""Exploratory IT/EN sentiment. No lexical evidence means no score."""
from collections import defaultdict
import csv
import json
from pathlib import Path

from restaurant_scraper.sentiment import calculate_sentiment


def summarize(rows):
    groups = defaultdict(dict)
    for key, text in rows:
        clean = " ".join((text or "").split()).casefold()
        if clean:
            groups[key][clean] = calculate_sentiment(clean)
    for key, items in groups.items():
        scores = [v for v in items.values() if v is not None]
        yield [key,len(items),len(scores),sum(scores)/len(scores) if scores else None]


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed",type=Path,help="Scrapy JSON containing restaurant entries with reviews")
    args = parser.parse_args()
    if args.feed:
        feed = json.loads(args.feed.read_text(encoding="utf-8-sig"))
        rows = [(r["source_url"],v["text"]) for r in feed for v in r.get("reviews",[])]
    else:
        from restaurant_scraper.database.connection import engine
        with engine.begin() as conn:
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
            rows = conn.exec_driver_sql("SELECT restaurant_id, review_text FROM reviews").all()
    results = list(summarize(rows))
    out = Path("data/processed") / ("sentiment_feed.csv" if args.feed else "sentiment_db.csv")
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter=";")
        writer.writerow(["restaurant","unique_texts","scored_texts","mean_positive_fraction"])
        writer.writerows(results)
    print("Unique texts:",sum(r[1] for r in results),"scored:",sum(r[2] for r in results))


if __name__ == "__main__":
    main()

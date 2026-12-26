"""Review analysis with optional Power BI publication. Omit raw review text from exports."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
from restaurant_scraper.aspects import Menu, analyze


def report(dishes, reviews, review_keys=None):
    menus = defaultdict(list)
    for rid,mid,name,cat in dishes:
        menus[rid].append((mid,name,cat))
    indexes = {}
    seen = set()
    totals = Counter()
    groups = defaultdict(Counter)
    details = []
    for rid,review_id,body in reviews:
        text = " ".join((body or "").split()).casefold()
        if not text or (rid,text) in seen:
            continue
        seen.add((rid,text))
        if review_keys is not None:
            review_keys.append((rid,review_id))
        totals[rid] += 1
        if rid not in indexes:
            indexes[rid] = Menu(menus[rid])
        for key,label in analyze(body,indexes[rid]).items():
            fields = key if key[0]=="piatto" else (*key,None,"","")
            groups[rid,fields][label] += 1
            details.append([rid,review_id,*fields,label])
    rows = []
    for (rid,fields),counts in groups.items():
        mentions = sum(counts.values())
        rows.append([rid,*fields,totals[rid],mentions,round(mentions/totals[rid],6),
                     *[counts[k] for k in ("positivo","negativo","misto","non valutato")]])
    return totals,rows,details


def publish(engine, keys, details):
    """Replace only the managed projection. Base rows include reviews with no matches."""
    from sqlalchemy import text
    records = [(rid,review,"testo",None,None,None,None,None) for rid,review in keys]
    records.extend(details)
    columns = "restaurant_id review_id tipo voce menu_item_id ricetta origine sentiment".split()
    with engine.begin() as conn:
        conn.exec_driver_sql("SET LOCAL lock_timeout='5s'")
        exists = conn.exec_driver_sql("SELECT to_regclass('public.review_signals')").scalar()
        if exists and conn.exec_driver_sql("SELECT obj_description('public.review_signals'::regclass)").scalar() != "Managed by scripts.review_insights":
            raise ValueError("Unmanaged table")
        conn.exec_driver_sql("""CREATE TABLE IF NOT EXISTS public.review_signals (
            restaurant_id integer NOT NULL, review_id integer NOT NULL,
            tipo text NOT NULL, voce text, menu_item_id integer,
            ricetta text, origine text, sentiment text)""")
        conn.exec_driver_sql("COMMENT ON TABLE public.review_signals IS 'Managed by scripts.review_insights'")
        conn.exec_driver_sql("LOCK TABLE public.review_signals IN EXCLUSIVE MODE")
        conn.exec_driver_sql("DELETE FROM public.review_signals")
        if records:
            conn.execute(text("INSERT INTO public.review_signals VALUES (" +
                              ",".join(":"+k for k in columns) + ")"),
                         [dict(zip(columns,row,strict=True)) for row in records])


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish",action="store_true",help="Refresh public.review_signals for Power BI")
    args = parser.parse_args()
    from restaurant_scraper.database.connection import engine
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        dishes = conn.exec_driver_sql("SELECT restaurant_id,id,dish_name,category FROM menu_items ORDER BY id").all()
        reviews = conn.exec_driver_sql("SELECT restaurant_id,id,review_text FROM reviews ORDER BY id").all()
    keys = []
    totals,rows,details = report(dishes,reviews,keys)
    if args.publish:
        publish(engine, keys, details)
    out = Path("data/processed")
    out.mkdir(exist_ok=True,parents=True)
    fields = ["tipo","voce","menu_item_id","ricetta","origine"]
    header = ["restaurant_id",*fields,"testi_unici","menzioni","quota_menzioni","positivi","negativi","misti","non_valutati"]
    for name,columns,items in [
        ("aspetti",header,[r for r in rows if r[1]=="aspetto"]),
        ("piatti",header,[r for r in rows if r[1]=="piatto"]),
        ("dettaglio",["restaurant_id","review_id",*fields,"sentiment"],details),
    ]:
        with (out / f"sentiment_{name}.csv").open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.writer(f,delimiter=";")
            writer.writerow(columns)
            writer.writerows(items)
    print("Menu items:",len(dishes),"unique reviews:",sum(totals.values()),"mentions:",len(details))


if __name__=="__main__":
    main()

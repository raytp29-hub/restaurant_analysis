"""Compare OSM venues with PostgreSQL without changing the analytical population."""
import csv
import json
import re
import unicodedata
from difflib import SequenceMatcher
from math import hypot
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

RAW = Path("data/raw/catania_osm.json")
QUERY = '[out:json][timeout:60];area["boundary"="administrative"]["admin_level"="8"]["name"="Catania"]->.ct;nwr["amenity"="restaurant"]["name"](area.ct);out center;'


def norm(value):
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", value.lower()))


def phone(value):
    return re.sub(r"\D", "", value or "")[-9:]


def classify(name, tel, x, y, known):
    key = norm(name)
    if not key:
        return "verificare", ""
    close = []
    for rid, other, number, lon, lat in known:
        distance = hypot((x-lon)*88000, (y-lat)*111000)
        if key == other or (len(tel)==9 and tel == number):
            return "possibile duplicato", rid
        if distance < 45 or (min(len(key),len(other)) >= 5 and (key in other or other in key or
            SequenceMatcher(None,key,other).ratio() >= .81)):
            close.append(str(rid))
    return ("verificare", ", ".join(close)) if close else ("candidato", "")


def main(refresh):
    from restaurant_scraper.database.connection import engine
    if refresh:
        url = "https://overpass-api.de/api/interpreter?" + urlencode({"data":QUERY})
        with urlopen(Request(url,headers={"User-Agent":"CataniaRestaurantResearch/1.0"}),timeout=75) as f:
            data = json.load(f)
        if not data.get("elements") or data.get("remark"):
            raise ValueError("Incomplete OSM response")
        RAW.parent.mkdir(exist_ok=True,parents=True)
        RAW.write_text(json.dumps(data),encoding="utf-8")
    data = json.loads(RAW.read_text(encoding="utf-8"))
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        known = [(str(i),norm(n),phone(p),float(x or 0),float(y or 0)) for i,n,p,x,y in
                 conn.exec_driver_sql("SELECT id,name,phone,longitude,latitude FROM restaurants")]
    out = Path("data/processed/ristoranti_osm.csv")
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";")
        w.writerow(["stato","confronto_id","nome","via","civico","cucina","lat","lon","fonte","data_osm"])
        for e in data["elements"]:
            t=e["tags"]
            pos=e.get("center",e)
            x,y=pos["lon"],pos["lat"]
            tel=phone(t.get("phone") or t.get("contact:phone"))
            name=t["name"]
            link=f"https://www.openstreetmap.org/{e['type']}/{e['id']}"
            status,ids=classify(name,tel,x,y,known)
            w.writerow([status,ids,name,t.get("addr:street"),t.get("addr:housenumber"),t.get("cuisine"),
                        y,x,link,data["osm3s"]["timestamp_osm_base"]])
            known.append((link,norm(name),tel,x,y))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--refresh",action="store_true")
    main(parser.parse_args().refresh)

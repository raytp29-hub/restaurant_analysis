"""Compare OSM candidates with the local Overture Places snapshot."""
import csv
import json
from collections import Counter
from pathlib import Path
from math import hypot
from scripts.discover_osm import norm, phone

OUT = Path("data/processed")


def match(rows, places, phones):
    hits = {r["fonte"]: [] for r in rows}
    for line in places:
        feature = json.loads(line)
        p = feature["properties"]
        name = (p.get("names") or {}).get("primary") or ""
        x,y = feature["geometry"]["coordinates"]
        numbers = {phone(v) for v in p.get("phones") or []}
        sources = sorted({s["dataset"] for s in p["sources"]})
        if not any("openstreetmap" not in s.lower() and s.lower() != "osm" for s in sources):
            continue
        for r in rows:
            distance = hypot((x-float(r["lon"]))*88000,(y-float(r["lat"]))*111000)
            if distance > 60:
                continue
            tel = phones.get(r["fonte"], "")
            exact = norm(name) == norm(r["nome"]) and len(norm(name)) >= 4
            same_number = len(tel)==9 and tel in numbers
            if not (exact or same_number):
                continue
            addr = (p.get("addresses") or [{}])[0].get("freeform")
            hits[r["fonte"]].append((feature["id"],name,round(distance,1),addr,
                                     ",".join(sources),exact,same_number))
    return hits


def main():
    raw = json.loads(Path("data/raw/catania_osm.json").read_text(encoding="utf-8"))
    phones = {f"https://www.openstreetmap.org/{e['type']}/{e['id']}":
              phone(e["tags"].get("phone") or e["tags"].get("contact:phone")) for e in raw["elements"]}
    with (OUT/"ristoranti_osm.csv").open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f,delimiter=";") if r["stato"]=="candidato"]
    with Path("data/raw/geocoding/ct_places.json").open(encoding="utf-8") as f:
        hits = match(rows,f,phones)
    counts = Counter()
    with (OUT/"verifica_candidati.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter=";")
        writer.writerow(["esito","nome","osm","lat","lon","overture_id","nome_overture","distanza_m","indirizzo","fonti","nome_uguale","telefono_uguale"])
        for r in rows:
            options = hits[r["fonte"]]
            status = "nessun riscontro"
            if options:
                status = "da verificare"
                if len(options)==1 and options[0][-2] and options[0][2]<=30:
                    status = "nome e posizione"
            counts[status]+=1
            for hit in options or [("",)*7]:
                writer.writerow([status,r["nome"],r["fonte"],r["lat"],r["lon"],*hit])
    print(counts)


if __name__ == "__main__":
    main()

"""Sample public locations in Switzerland."""
import argparse
import csv
import json
import random
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from tiles import point


def fetch(url):
    req = Request(url, headers={"User-Agent": "TransitTiles/1.0 (github.com/y9295915-pixel/transit-tiles)"})
    with urlopen(req, timeout=25) as res:
        return json.load(res)


def transit_seconds(data, when):
    if data.get("errors") or not isinstance(data.get("connections"), list):
        raise ValueError("Timetable API error")
    if not data["connections"]:
        return None
    arrivals = [c["to"]["arrivalTimestamp"] for c in data["connections"]
                if c["from"]["departureTimestamp"] >= when.timestamp()]
    if not arrivals or min(arrivals) <= when.timestamp():
        raise ValueError("No valid future arrival")
    return int(min(arrivals) - when.timestamp())


def query(a, b, when):
    params = {"from": f"{a[1]},{a[2]}", "to": f"{b[1]},{b[2]}",
              "date": when.strftime("%Y-%m-%d"), "time": when.strftime("%H:%M"), "limit": 4}
    pt = transit_seconds(fetch("https://transport.opendata.ch/v1/connections?" + urlencode(params)), when)
    coords = f"{a[2]},{a[1]};{b[2]},{b[1]}"
    car = fetch("https://router.project-osrm.org/route/v1/driving/" + coords + "?overview=false")
    if car.get("code") != "Ok" or any(w["distance"] > 500 for w in car["waypoints"]):
        raise ValueError("Driving route missing or road snap exceeds 500 m")
    return dict(origin=a, destination=b, transit_s=pt, car_s=car["routes"][0]["duration"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("points", type=Path)
    p.add_argument("departure", help="Swiss local time YYYY-MM-DDTHH:MM")
    p.add_argument("output", type=Path)
    p.add_argument("--sample", type=int, help="destinations per origin")
    p.add_argument("--seed", type=int, default=1)
    args = p.parse_args()
    when = datetime.strptime(args.departure, "%Y-%m-%dT%H:%M").replace(tzinfo=ZoneInfo("Europe/Zurich"))
    if when.utcoffset() != when.replace(fold=1).utcoffset():
        p.error("Choose an unambiguous local time outside the DST transition")
    points = {"from": [], "to": []}
    with args.points.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            item = [row["name"], float(row["lat"]), float(row["lon"])]
            point(item)
            points[row["role"]].append(item)
    rng = random.Random(args.seed)
    n = len(points["to"]) if args.sample is None else args.sample
    if not 1 <= n <= len(points["to"]) or not 1 <= n * len(points["from"]) <= 12:
        p.error("Choose 1–12 pairs for this small public-service sampler")
    if args.output.exists():
        p.error("Output exists")
    rows = []
    for a in points["from"]:
        for b in rng.sample(points["to"], n):
            print(a[0], "->", b[0], flush=True)
            rows.append(query(a,b,when))
            time.sleep(2)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(dict(departure=when.isoformat(), routes=rows), f, indent=2)


if __name__ == "__main__":
    main()

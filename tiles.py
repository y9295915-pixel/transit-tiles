"""Map paired transit and driving times."""
import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape


def point(item):
    name, lat, lon = item
    if not isinstance(name, str) or not name.strip() or not (-85 <= lat <= 85 and -180 <= lon <= 180):
        raise ValueError("Invalid point")


def grid(data, km):
    rows = data["routes"]
    if not rows or not math.isfinite(km) or km <= 0:
        raise ValueError("Need routes and a positive cell size")
    when = datetime.fromisoformat(data["departure"])
    if when.tzinfo is None:
        raise ValueError("Include departure UTC offset")
    for row in rows:
        point(row["origin"])
        point(row["destination"])
        for value in [row["car_s"]] + ([] if row["transit_s"] is None else [row["transit_s"]]):
            if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
                raise ValueError("Expected positive seconds")
    south = min(r["origin"][1] for r in rows)
    west = min(r["origin"][2] for r in rows)
    dx = 111.195 * math.cos(math.radians(south))
    cells = defaultdict(list)
    for r in rows:
        _, lat, lon = r["origin"]
        x = math.floor((lon-west)*dx/km)
        y = math.floor((lat-south)*111.195/km)
        if max(x,y) >= 60:
            raise ValueError("Grid exceeds 60 cells per side. Increase --km")
        cells[x,y].append(r)
    for (x,y), group in sorted(cells.items()):
        ratios = [r["transit_s"]/r["car_s"] for r in group if r["transit_s"] is not None]
        names = " / ".join(sorted({r["origin"][0] for r in group}))
        yield (x,y,south+y*km/111.195,west+x*km/dx,names,len(ratios),len(group),
               median(ratios) if ratios else None)


def render(cells, data, km):
    cols = max(c[0] for c in cells)+1
    rows = max(c[1] for c in cells)+1
    step = 142
    width, height = max(760,cols*step+80), rows*step+245
    left = (width-cols*step)/2
    colors = ["#08695d","#346997","#9d501e","#983340","#53626c"]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,sans-serif" fill="#183041">',
           '<rect width="100%" height="100%" fill="#f7fafb"/>',
           '<text x="32" y="44" font-size="26" font-weight="bold">Transit time / driving time</text>',
           f'<text x="32" y="74">Median by origin · {km:g} km cells · {escape(data["departure"])} · North ↑</text>']
    for i,label in enumerate(["≤ 1.25×","≤ 2×","≤ 3×","> 3×","No itinerary"]):
        x = 32+i*137
        svg.append(f'<rect x="{x}" y="94" width="17" height="17" fill="{colors[i]}"/><text x="{x+24}" y="108">{label}</text>')
    for x in range(cols):
        for y in range(rows):
            svg.append(f'<rect x="{left+x*step}" y="{134+y*step}" width="138" height="138" fill="#e2eaee"/>')
    for x,y,lat,lon,name,found,total,ratio in cells:
        color = colors[4 if ratio is None else sum(ratio>t for t in (1.25,2,3))]
        value = "—" if ratio is None else f"{ratio:.2f}×"
        short = name if len(name)<=14 else name[:13]+"…"
        svg.append(f'<g transform="translate({left+x*step} {134+(rows-y-1)*step})" fill="white" text-anchor="middle">'
                   f'<title>{escape(name)} · SW {lat:.5f}, {lon:.5f}</title>'
                   f'<rect width="138" height="138" rx="5" fill="{color}"/>'
                   f'<text x="69" y="32" font-size="14">{escape(short)}</text>'
                   f'<text x="69" y="79" font-size="28" font-weight="bold">{value}</text>'
                   f'<text x="69" y="112" font-size="14">{found}/{total} found</text></g>')
    for i,line in enumerate(["Found = transit itineraries / sampled pairs. Pale cells = unsampled.",
                             "Missing itineraries excluded from median. Driving estimates omit live traffic.",
                             "Swiss sampler: transport.opendata.ch · OSRM · © OpenStreetMap contributors"]):
        svg.append(f'<text x="32" y="{height-76+25*i}" font-size="14">{line}</text>')
    return "\n".join(svg+["</svg>"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path,help="new directory")
    p.add_argument("--km",type=float,default=5)
    args = p.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8-sig"))
    cells = list(grid(data,args.km))
    svg = render(cells,data,args.km)
    args.output.mkdir()
    (args.output/"map.svg").write_text(svg,encoding="utf8")
    with (args.output/"cells.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["east","north","south_lat","west_lon","origins","found","pairs","median_ratio"])
        for x,y,lat,lon,name,*stats in cells:
            if name.lstrip().startswith(("=","+","-","@")):
                name = "'" + name
            writer.writerow([x,y,lat,lon,name,*stats])


if __name__ == "__main__":
    main()

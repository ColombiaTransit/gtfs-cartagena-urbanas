"""Freeze the lines of build/work/lines.json as the tables in data/: patterns, shapes and stops.

Run build_lines.py first. A line gets the street stops of Transcaribe that it passes in the same direction,
with the same stop_id as in the Transcaribe feed. Where the next stop is far away, stops are estimated,
at a crossing if possible.
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from roadnet import RoadNet, haversine, norm

ROOT = Path(__file__).resolve().parents[1]
NEAR, GAP, MIN = 25, 400, 180  # m: stop beside the line, wanted distance, least distance
KEEP = ("amenity=school", "amenity=university", "amenity=college", "amenity=hospital", "amenity=clinic", "shop=mall", "shop=supermarket",
        "amenity=place_of_worship", "leisure=park", "amenity=marketplace", "amenity=police", "leisure=stadium", "tourism=hotel")


# Names in OpenStreetMap that nobody uses in the street, and spelling
WORDS = [("Vía Barranquilla - Cartagena", "Vía al Mar"), ("Vía Cartagena - Bayunca", "La Cordialidad"), ("Carretera de la Cordialidad", "La Cordialidad"),
         ("Avenida de La Cordialidad", "La Cordialidad"), ("Via a Menbrillar", "Vía a Membrillal"), ("Avenida el ", "Avenida El "), ("Nuñez", "Núñez"),
         ("Espiritu", "Espíritu"), ("Malecon", "Malecón"), ("Cancer", "Cáncer"), ("policia", "Policía"), ("Tiendas ARA", "Tienda Ara")]


def read(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (ROOT / "data" / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def clean(name):
    for a, b in WORDS:
        name = name.replace(a, b)
    return name.strip()


def bearing(p, q):
    return math.degrees(math.atan2((q[0] - p[0]) * math.cos(math.radians(p[1])), q[1] - p[1])) % 360


def turn(a, b):
    return abs((a - b + 180) % 360 - 180)


class Line:
    def __init__(self, points):
        self.p, self.d = points, [0.0]
        for a, b in zip(points, points[1:]):
            self.d.append(self.d[-1] + haversine(a, b))

    def at(self, dist):
        i = max(0, min(len(self.p) - 2, next((k for k, d in enumerate(self.d) if d > dist), len(self.p) - 1) - 1))
        f = min(1, max(0, (dist - self.d[i]) / (self.d[i + 1] - self.d[i])))
        a, b = self.p[i], self.p[i + 1]
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)

    def heading(self, dist):
        return bearing(self.at(max(0, dist - 15)), self.at(min(self.d[-1], dist + 15)))

    def passes(self, at, limit):
        """[(distance along the line, metres beside it)], one for each time the line passes."""
        kx, ky, hits = 111320 * math.cos(math.radians(at[1])), 110540, []
        for i, (a, b) in enumerate(zip(self.p, self.p[1:])):
            ax, ay, bx, by = (a[0] - at[0]) * kx, (a[1] - at[1]) * ky, (b[0] - at[0]) * kx, (b[1] - at[1]) * ky
            if min(abs(ax), abs(bx)) > 300 or min(abs(ay), abs(by)) > 300:
                continue
            dx, dy = bx - ax, by - ay
            f = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
            off = math.hypot(ax + f * dx, ay + f * dy)
            if off <= limit:
                hits.append((self.d[i] + f * (self.d[i + 1] - self.d[i]), off))
        out = []
        for h in sorted(hits):
            if out and h[0] - out[-1][0] < 120:
                if h[1] < out[-1][1]:
                    out[-1] = h
            else:
                out.append(h)
        return out


class Names:
    def __init__(self, R):
        self.R, self.grid, self.streets = R, defaultdict(list), defaultdict(list)
        for n, c in R.coord.items():
            names = {}
            for w in R.node_ways[n]:
                name = clean(R.ways[w].get("name") or "")
                if name and R.ways[w].get("highway") != "service" and not name.lower().startswith(("transcaribe", "salida", "entrada", "acceso", "retorno")):
                    names.setdefault(norm(name), name)
            cell = int(c[0] // 0.001), int(c[1] // 0.001)
            if len(names) > 1 and len(set(names.values())) > 1:
                self.grid[cell].append((c, sorted(names.values(), key=lambda s: (not s.startswith(("Avenida", "Transversal", "Corredor", "Vía")), s))))
            for name in names.values():
                self.streets[cell].append((c, name))
        rows = read("sources/osm/pois.csv")
        point = lambda r: (float(r["lon"]), float(r["lat"]))
        self.pois = [(point(r), r["name"]) for r in rows if r["kind"].startswith(KEEP) and 4 < len(r["name"]) < 36 and not r["name"].isupper()]
        self.pois = [(p, clean(n)) for p, n in self.pois]
        self.places = [(point(r), clean(r["name"])) for r in rows if r["kind"] in ("place=neighbourhood", "place=suburb", "place=quarter", "place=village", "place=hamlet")
                       and "manzana" not in r["name"].lower()]
        self.villages = [((float(r["lon"]), float(r["lat"])), r["name"]) for r in read("sources/places.csv")]

    def near(self, grid, at, limit):
        x, y = int(at[0] // 0.001), int(at[1] // 0.001)
        found = [(haversine(c, at), v) for i in (-1, 0, 1) for j in (-1, 0, 1) for c, v in grid[x + i, y + j]]
        return min((f for f in found if f[0] <= limit), default=None, key=lambda f: f[0])

    def crossing(self, at, limit=45):
        found = self.near(self.grid, at, limit)
        return found and f"{found[1][0]} con {found[1][1]}"

    def closest(self, points, at, limit):
        found = min(((haversine(c, at), n) for c, n in points), default=None)
        return found[1] if found and found[0] <= limit else None

    def __call__(self, at):
        name = self.crossing(at)
        if name:
            return name
        village = self.closest(self.villages, at, 1500)
        street = self.near(self.streets, at, 40)
        street = street and street[1]
        place = self.closest(self.pois, at, 130) or self.closest(self.places, at, 700) or village or self.closest(self.places + self.villages, at, 4000)
        if street and place and place not in street:
            return f"{street} - {place}"
        return street or place or "La Cordialidad"  # only the road to Bayunca is this empty


def main():
    lines = {p: Line([tuple(x) for x in v]) for p, v in json.loads((ROOT / "build/work/lines.json").read_text()).items()}
    names = Names(RoadNet())
    end_names = [((float(r["lon"]), float(r["lat"])), r["name"]) for r in read("sources/ends.csv")]
    known = [((float(r["lon"]), float(r["lat"])), r["stop_id"], [int(b) for b in r["bearings"].split()]) for r in read("sources/transcaribe_stops.csv")]
    stops = {r["stop_id"]: dict(stop_id=r["stop_id"], stop_name=r["stop_name"], lat=r["lat"], lon=r["lon"], source="transcaribe") for r in read("sources/transcaribe_stops.csv")}
    made = []  # estimated stops: (position, id, bearing)
    count = 0

    def new(line, dist, end=False):
        nonlocal count
        at, head = line.at(dist), line.heading(dist)
        side = math.radians(head + 90)  # on the right-hand side of the road
        spot = (round(at[0] + 7 * math.sin(side) / 109500, 6), round(at[1] + 7 * math.cos(side) / 110540, 6))
        count += 1
        sid = f"U{count:04d}"
        stops[sid] = dict(stop_id=sid, stop_name=(end and names.closest(end_names, at, 250)) or names(at), lat=spot[1], lon=spot[0], source="estimated")
        made.append((spot, sid, [round(head)]))
        return sid

    patterns, shapes = [], []
    todo = read("sources/patterns.csv")
    for row in sorted(todo, key=lambda r: -lines[r["line"]].d[-1]):
        line = lines[row["line"]]
        total = line.d[-1]
        # ends: an existing stop close by, else a new one
        fits = lambda pool, limit: [(d, off, sid) for at, sid, heads in pool for d, off in line.passes(at, limit) if min(turn(line.heading(d), h) for h in heads) < 50]
        chosen = []
        for d, off, sid in sorted(fits(known, NEAR), key=lambda f: f[1]):
            if all(abs(d - c[0]) >= MIN for c in chosen) and 120 < d < total - 120:
                chosen.append((d, sid))
        ends = []
        for d in (0.0, total):
            at = line.at(d)
            old = [(haversine(at, p), sid) for p, sid, h in made if haversine(at, p) < 60 and min(turn(line.heading(d), x) for x in h) < 100]
            ends.append((d, min(old)[1] if old else new(line, d, True)))
        chosen = sorted(chosen + ends)
        result = [chosen[0]]
        for after in chosen[1:]:
            while after[0] - result[-1][0] > GAP + 200:
                last = result[-1][0]
                outside = line.at(last + GAP)[1] > 10.50 or line.at(last + GAP)[0] > -75.43
                lo, hi = last + 250, min(last + (1300 if outside else 580), after[0] - MIN)
                pool = [(abs(d - last - GAP), d, sid) for d, off, sid in fits(made, 14) if lo <= d <= hi and sid != result[-1][1]]
                if pool:
                    _, d, sid = min(pool)
                else:
                    options = [lo + 15 * k for k in range(int((hi - lo) // 15) + 1)] or [min(last + GAP, (last + after[0]) / 2)]
                    goal = last + (1000 if outside else GAP)
                    d = min(options, key=lambda o: abs(o - goal) - (150 if names.crossing(line.at(o), 18) else 0))
                    sid = new(line, d)
                result.append((d, sid))
            result.append(after)
        # the same stop twice in a row (a small loop) counts once
        clean = [r for i, r in enumerate(result) if not i or r[1] != result[i - 1][1]]
        for i, (d, sid) in enumerate(clean, 1):
            patterns.append(dict(pattern_id=row["pattern_id"], sequence=i, stop_id=sid, shape_dist_traveled=round(d, 1), run_seconds=round(d / total * 60 * int(row["run_min"]))))
        for i, (p, d) in enumerate(zip(line.p, line.d), 1):
            shapes.append(dict(pattern_id=row["pattern_id"], sequence=i, lat=p[1], lon=p[0], shape_dist_traveled=round(d, 1)))
    used = {p["stop_id"] for p in patterns}
    rows = [s for k, s in sorted(stops.items()) if k in used]
    order = [r["pattern_id"] for r in todo]
    key = lambda r: (order.index(r["pattern_id"]), r["sequence"])
    write("patterns", sorted(patterns, key=key))
    write("shapes", sorted(shapes, key=key))
    write("stops", rows)
    per = defaultdict(list)
    for p in patterns:
        per[p["pattern_id"]].append(p)
    for pid in order:
        d = [p["shape_dist_traveled"] for p in per[pid]]
        gaps = [b - a for a, b in zip(d, d[1:])]
        print(f"{pid:7} {len(d):3} stops, {sum(not str(p['stop_id']).startswith('U') for p in per[pid]):3} of Transcaribe, gap {min(gaps):4.0f} - {max(gaps):5.0f} m")
    print(len(rows), "stops,", sum(r["source"] == "transcaribe" for r in rows), "of Transcaribe")


if __name__ == "__main__":
    main()

"""Make the lines of the feed from the lines of Mapatón Cartagena 2019 and the changes of 2025.

Writes build/work/lines.json: pattern -> list of (lon, lat). The syntax of sources/lines.csv:
  line C12--1         a line of Mapatón, turned round when it runs against the one-way streets
  from/to lat,lon     keep only the part of the last line from / to the point nearest to this place
  via lat,lon         go there over the roads of OpenStreetMap
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from roadnet import RoadNet, haversine

ROOT = Path(__file__).resolve().parents[1]
CELL = 0.0006


def read(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def segments(R):
    grid = defaultdict(list)
    for a, edges in R.adj.items():
        for b, _, way in edges:
            p, q = R.coord[a], R.coord[b]
            one = a not in {n for n, _, _ in R.adj.get(b, ())}
            n = max(1, int(haversine(p, q) // 25))
            for k in range(n + 1):
                x, y = p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n
                grid[int(x // CELL), int(y // CELL)].append((x, y, math.atan2(q[1] - p[1], q[0] - p[0]), one))
    return grid


def with_traffic(line, grid):
    """Metres along one-way streets: (in the right direction, against it)."""
    right = wrong = 0
    for p, q in zip(line, line[1:]):
        d = haversine(p, q)
        if d < 5:
            continue
        x, y, h = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, math.atan2(q[1] - p[1], q[0] - p[0])
        near = [(haversine((x, y), (s[0], s[1])), s) for i in (-1, 0, 1) for j in (-1, 0, 1)
                for s in grid[int(x // CELL) + i, int(y // CELL) + j] if abs(math.cos(s[2] - h)) > 0.85]
        near = [n for n in near if n[0] < 25]
        if near:
            _, s = min(near)
            if s[3]:
                right, wrong = (right + d, wrong) if math.cos(s[2] - h) > 0 else (right, wrong + d)
    return right, wrong


def nearest_index(line, at):
    return min(range(len(line)), key=lambda i: haversine(line[i], at))


def main():
    R = RoadNet()
    grid = segments(R)
    raw = defaultdict(list)
    for r in read("sources/mapaton_2019_lines.csv"):
        raw[r["line"]].append((float(r["lon"]), float(r["lat"])))
    turned = {}
    for k, line in raw.items():
        right, wrong = with_traffic(line, grid)
        turned[k] = wrong > right
        if wrong > right:
            raw[k] = line[::-1]
    steps = defaultdict(list)
    for r in read("sources/lines.csv"):
        steps[r["pattern_id"]].append((r["step"], r["value"]))
    out = {}
    for pid, todo in steps.items():
        line, start, trim = [], 0, None
        for step, value in todo:
            if step == "line":
                new = raw[value]
                if trim:
                    new = new[nearest_index(new, trim):]
                    trim = None
                start = len(line)
                if line and haversine(line[-1], new[0]) > 30:  # join over the road
                    path, _ = R.route(R.nearest(line[-1]), R.nearest(new[0]))
                    line += [R.coord[n] for n in path]
                line += new
                continue
            lat, lon = map(float, value.split(","))
            if step == "from":  # applies to the next line
                trim = (lon, lat)
            elif step == "to":
                line = line[:start + nearest_index(line[start:], (lon, lat)) + 1]
            elif step == "via":
                if not line:
                    line = [R.coord[R.nearest((lon, lat))]]
                else:
                    path, _ = R.route(R.nearest(line[-1]), R.nearest((lon, lat)))
                    line += [R.coord[n] for n in path]
        clean = [line[0]]
        for p in line[1:]:
            if haversine(clean[-1], p) > 1:
                clean.append(p)
        right, wrong = with_traffic(clean, grid)
        km = sum(haversine(a, b) for a, b in zip(clean, clean[1:])) / 1000
        print(f"{pid:8} {km:5.1f} km, one-way streets {right / 1000:4.1f} right {wrong / 1000:4.1f} wrong, "
              f"{clean[0][1]:.4f},{clean[0][0]:.4f} -> {clean[-1][1]:.4f},{clean[-1][0]:.4f}")
        out[pid] = [(round(x, 6), round(y, 6)) for x, y in clean]
    work = ROOT / "build/work"
    work.mkdir(parents=True, exist_ok=True)
    (work / "lines.json").write_text(json.dumps(out))
    print("turned round:", ", ".join(k for k, v in turned.items() if v))


if __name__ == "__main__":
    main()

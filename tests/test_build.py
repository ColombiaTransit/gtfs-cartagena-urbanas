import csv
import math
import sys
import unittest
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_gtfs as b


def dist(a, c):
    return math.hypot((a[0] - c[0]) * 110600, (a[1] - c[1]) * 109500)


class FeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = b.build(date(2026, 12, 23))
        cls.stops = {s["stop_id"]: (float(s["stop_lat"]), float(s["stop_lon"])) for s in cls.t["stops"]}
        cls.lines, cls.patterns = defaultdict(list), defaultdict(list)
        for p in cls.t["shapes"]:
            cls.lines[p["shape_id"]].append((float(p["shape_dist_traveled"]), float(p["shape_pt_lat"]), float(p["shape_pt_lon"])))
        for r in b.read("patterns"):
            cls.patterns[r["pattern_id"]].append(r)
        with (ROOT / "sources/transcaribe_stops.csv").open(encoding="utf-8", newline="") as f:
            cls.transcaribe = {r["stop_id"]: r for r in csv.DictReader(f)}

    def km(self, pid):
        return self.lines[pid][-1][0] / 1000

    def minutes(self, pid):
        return int(self.patterns[pid][-1]["run_seconds"]) / 60

    def test_routes(self):
        self.assertEqual({r["route_short_name"] for r in self.t["routes"]},
                         {"15", "16", "20", "25", "29A", "29B", "30A", "31", "34", "36", "37", "37B", "38", "44", "46", "47", "Bayunca"})
        ways = defaultdict(set)
        for t in self.t["trips"]:
            ways[t["route_id"]].add(t["direction_id"])
        self.assertTrue(all(w == {"0", "1"} for w in ways.values()))

    def test_decisions_of_2025(self):
        first = lambda pid: [(f["start_time"], f["end_time"], f["headway_secs"] / 60) for f in self.t["frequencies"] if f["trip_id"] == pid + "-weekday"]
        self.assertEqual(first("47_0"), [("05:20:00", "18:22:00", 6)])
        self.assertEqual(first("30A_0"), [("04:00:00", "19:00:00", 10)])
        self.assertEqual(first("37B_0")[0][::2], ("04:00:00", 10))
        trips = lambda pid: sum(math.ceil((b.datetime.strptime(e, "%H:%M:%S") - b.datetime.strptime(s, "%H:%M:%S")).seconds / 60 / h) for s, e, h in first(pid))
        self.assertAlmostEqual(trips("47_0"), 130, delta=1)
        self.assertEqual((trips("47M_0"), trips("47P_0")), (18, 8))
        self.assertAlmostEqual(self.km("30A_0") + self.km("30A_1"), 59.455, delta=6)
        self.assertAlmostEqual(self.minutes("37B_0") + self.minutes("37B_1"), 210, delta=2)

    def test_distances(self):
        for pid, line in self.lines.items():
            for p, q in zip(line, line[1:]):
                self.assertLess(abs(dist(p[1:], q[1:]) - (q[0] - p[0])), 4, pid)
            stops = [float(s["shape_dist_traveled"]) for s in self.patterns[pid]]
            self.assertEqual((stops[0], stops[-1]), (0, line[-1][0]), pid)
            for x, y in zip(stops, stops[1:]):
                self.assertTrue(100 < y - x < 1300, (pid, y - x))

    def test_stops_lie_beside_their_line(self):
        for pid, stops in self.patterns.items():
            line = self.lines[pid]
            for s in stops:
                d = float(s["shape_dist_traveled"])
                i = next((k for k, p in enumerate(line) if p[0] >= d), len(line) - 1)
                p, q = line[max(0, i - 1)], line[i]
                f = (d - p[0]) / (q[0] - p[0]) if q[0] > p[0] else 0
                at = (p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f)
                self.assertLess(dist(at, self.stops[s["stop_id"]]), 61 if s in (stops[0], stops[-1]) else 27, (pid, s["stop_id"]))

    def test_stops_of_transcaribe_keep_their_id(self):
        shared = [s for s in b.read("stops") if s["source"] == "transcaribe"]
        self.assertGreater(len(shared), 300)
        for s in shared:
            self.assertEqual((s["lat"], s["lon"], s["stop_name"]), tuple(self.transcaribe[s["stop_id"]][k] for k in ("lat", "lon", "stop_name")))
        self.assertTrue(all(s["stop_id"].startswith("U") for s in b.read("stops") if s["source"] == "estimated"))

    def test_directions_belong_together(self):
        for pid in {p.split("_")[0] for p in self.patterns}:
            out, back = self.patterns[pid + "_0"], self.patterns[pid + "_1"]
            for x, y in ((out[-1], back[0]), (out[0], back[-1])):
                self.assertLess(dist(self.stops[x["stop_id"]], self.stops[y["stop_id"]]), 700, pid)

    def test_speeds_are_plausible(self):
        for pid, stops in self.patterns.items():
            speed = self.km(pid) / self.minutes(pid) * 60
            self.assertTrue(10 < speed < 33, (pid, speed))
            times = [int(s["run_seconds"]) for s in stops]
            self.assertEqual(times, sorted(set(times)), pid)

    def test_names(self):
        for s in self.t["stops"]:
            self.assertNotRegex(s["stop_name"], r"(?i)^\s*$|\s{2}|[-,]$|(?-i:[A-ZÑ]{9,})")
        self.assertTrue(all(t["trip_headsign"] for t in self.t["trips"]))

    def test_calendar_and_bands(self):
        last = {}
        for f in self.t["frequencies"]:
            self.assertLess(f["start_time"], f["end_time"])
            self.assertGreaterEqual(f["start_time"], last.get(f["trip_id"], ""))
            last[f["trip_id"]] = f["end_time"]
        self.assertEqual(set(last), {t["trip_id"] for t in self.t["trips"]})
        self.assertEqual({r["date"] for r in self.t["calendar_dates"] if r["exception_type"] == 1}, {"20261225", "20270101", "20270111", "20270322"})
        self.assertEqual({s["stop_id"] for s in self.t["stop_times"]}, set(self.stops))


if __name__ == "__main__":
    unittest.main()

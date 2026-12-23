"""Check the built feed and print the release notes in Markdown."""
import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/ColombiaTransit/gtfs-cartagena-urbanas"


def main(directory):
    notices = json.loads((directory / "validation/report.json").read_text())["notices"]
    count = lambda level: sum(n.get("totalNotices", 0) for n in notices if n.get("severity") == level)
    if count("ERROR"):
        raise SystemExit("Validator errors; refusing release")
    with zipfile.ZipFile(directory / "gtfs-cartagena-urbanas.zip") as z:
        rows = lambda name: list(csv.DictReader(io.StringIO(z.read(name + ".txt").decode())))
        routes, stops, info, agencies = rows("routes"), rows("stops"), rows("feed_info")[0], {a["agency_id"]: a["agency_name"] for a in rows("agency")}
    read = lambda name: list(csv.DictReader((ROOT / "data" / name).open(encoding="utf-8", newline="")))
    shared = sum(r["source"] == "transcaribe" for r in read("stops.csv"))
    known = {r["route_id"]: r for r in read("routes.csv")}
    route_of = {r["pattern_id"].split("_")[0]: r["route_id"] for r in read("directions.csv")}
    service = defaultdict(list)
    for r in read("service.csv"):
        if r["day"] == "weekday":
            service[route_of[r["variant"]]].append(r)
    day = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"

    def every(rid):
        n = sorted({int(r["headway_min"]) for r in service[rid]})
        return f"{n[0]}-{n[-1]}" if len(n) > 1 else str(n[0])

    def hours(rid):
        out = []
        for a, e in sorted({(x["start"], x["end"]) for x in service[rid]}):
            if out and a <= out[-1][1]:
                out[-1][1] = max(e, out[-1][1])
            else:
                out.append([a, e])
        return ", ".join("-".join(x) for x in out)

    table = "\n".join(
        f"| {r['route_short_name']} | {r['route_long_name']} | {agencies[r['agency_id']] if r['agency_id'] != 'TPC' else 'several'} | {known[r['route_id']]['line_source']} | "
        f"{hours(r['route_id'])} | {every(r['route_id'])} |" for r in routes)
    print(f"""GTFS feed for the city buses (*busetas*, transporte público colectivo) of Cartagena de Indias and the villages around it. Unofficial: made by ColombiaTransit, not by the DATT or the companies.

**The lines were recorded in the bus in 2019. They are good, but most headways are also from 2019, and all passing times and most stops are estimates.**

**Download:** {REPO}/releases/latest/download/gtfs-cartagena-urbanas.zip

Transcaribe is in [another feed](https://github.com/ColombiaTransit/gtfs-cartagena). You can use both together: a stop that they share has the same `stop_id`.

Valid from {day(info['feed_start_date'])} to {day(info['feed_end_date'])}. {len({r['route_short_name'] for r in routes})} routes, {len(stops)} stops. MobilityData validator: errors 0, warnings {count('WARNING')}.

## Which routes run

No complete list of today exists. In July 2026 the director of the DATT, the transport authority, [spoke of 14 routes](https://www.eluniversal.com.co/cartagena/2026/07/14/datt-revela-el-plan-para-mejorar-la-movilidad-en-cartagena-y-reducir-los-trancones/), of which seven had been changed, but did not name them. This feed has the routes that are on the DATT list of November 2020, or in a study of 2021, and that no source calls closed. **Some of them may have stopped or changed.**

## Assumptions

- **Lines:** Mapatón Cartagena, June and July 2019. Most of these lines were stored back to front; they are turned round, which fits the one-way streets.
- **Changes since then:** the streets of 29A, 30A, 37B and 47 in documents and news of the DATT of 2025 match the lines of 2019. Added for 2025: 30A to Ciudadela de la Paz, 37B by Crisanto Luque, 37 by San Fernando and El Socorro, and 47 to Manzanillo del Mar, Tierra Baja and Puerto Rey. The exact streets of 37 are not known.
- **Headways:** for 30A, 37B and 47 from the DATT in 2025. The headway of 37B by Crisanto Luque is assumed to be the same as by Zaragocilla. All others were counted in 2019. For 37 this is the count of the microbuses that ran between El Rodeo and the centre. **The counts of 2019 can be too good:** on 37B they gave a bus every 2 to 4 minutes, the DATT says every 10. Routes 38 and Bayunca are doubtful too.
- **Saturdays and Sundays:** headways of 2019, estimated for 30A and 37B. Public holidays run as Sundays.
- **Hours:** for 30A and 47 from the DATT in 2025; for 37B the first bus from the DATT in 2025. The others are the hours in which buses were seen in the study of 2021.
- **Travel times:** the time of the whole trip in 2019, or the time of a round trip in a document of 2025 (30A, 37B), divided over the stops by distance. Buses are slower in the rush hour.
- **Stops:** {shared} are street stops of Transcaribe that the bus passes in the same direction. The other {len(stops) - shared} are estimated, about every 400 m, and further apart outside the city. Buses stop on request.
- **Fares:** Decreto 016 of 2026. COP 4,000 in the city, 3,900 for the microbuses of route 36, and more to some villages.

## Not in the feed

- Route 3 (Ternera): its drivers [wanted to move to route 31](https://www.eluniversal.com.co/cartagena/buseteros-de-nueva-ruta-de-zaragocilla-estan-siendo-multados-II6039129) in 2022.
- The buses of Renaciente to Arroyo Grande and Arroyo de Piedra: the headway is not known.
- Buses to Turbaco, Arjona and Turbana, shared taxis, jeeps and boats.

## Routes

The headway is for working days, per branch. Routes 37B, 46 and 47 have two or more branches that share a large part of the line.

| Route | Name | Company | Line | Hours | Every (min) |
|---|---|---|---|---|---|
{table}

Corrections are welcome as an [issue]({REPO}/issues), in Spanish or English. [PROVENANCE.md]({REPO}/blob/main/data/PROVENANCE.md) describes the sources.

Lines: *Mapping urban transport in Cartagena*, C. Erik Vergel Tovar, Universidad de los Andes, [doi:10.57924/TOHB9A](https://doi.org/10.57924/TOHB9A), CC0. Contains data © OpenStreetMap contributors, available under the [ODbL](https://www.openstreetmap.org/copyright).

> **En español:** feed no oficial de las busetas de Cartagena. Los recorridos se registraron en 2019 y se actualizaron con los cambios del DATT de 2025. La mayoría de las frecuencias son de 2019. Las horas de paso y la mayoría de los paraderos son estimados. Algunas rutas pueden haber cambiado.""")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

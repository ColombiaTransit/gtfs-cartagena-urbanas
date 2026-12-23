# GTFS Cartagena city buses (TPC)

GTFS feed for the city buses (*busetas*, transporte público colectivo) of Cartagena de Indias, Colombia, and the villages around it: 17 routes, among them Pasacaballos, Bayunca, Punta Canoa, La Boquilla and Manzanillo del Mar.

**Download:** https://github.com/ColombiaTransit/gtfs-cartagena-urbanas/releases/latest/download/gtfs-cartagena-urbanas.zip

This feed is unofficial. The lines were recorded in 2019 and updated to the changes of 2025. Most headways are from 2019. All passing times and most stops are estimates, and some routes may have changed. The [release notes](https://github.com/ColombiaTransit/gtfs-cartagena-urbanas/releases/latest) list all routes and assumptions.

**For a trip planner**, use [gtfs-cartagena-metropolitana.zip](https://github.com/ColombiaTransit/gtfs-cartagena/releases/latest/download/gtfs-cartagena-metropolitana.zip): Transcaribe and the city buses in one feed. It is made in [gtfs-cartagena](https://github.com/ColombiaTransit/gtfs-cartagena). Stops that are the same have the same `stop_id` in both feeds, so do not change those IDs here. Do not load the combined feed together with the separate feeds: all trips would then be there twice.

## Building and releasing

```sh
pip install 'holidays>=0.60,<1'
python scripts/build_gtfs.py
```

This writes `build/gtfs-cartagena-urbanas.zip` from the tables in `data/`. The calendar covers three months from the build date; use `--start` for another date. [PROVENANCE.md](data/PROVENANCE.md) describes every table and how it was made.

*Build and validate GTFS* does the same with tests and the MobilityData validator. *Release GTFS* publishes the feed when the data or scripts change on `main`, and every month to extend the calendar. The download address stays the same.

## Changing a line

1. Change the steps of the line in `sources/lines.csv`. The syntax is in `scripts/build_lines.py`.
2. Run `python scripts/build_lines.py` and `python scripts/make_tables.py`. The numbers of estimated stops can change.
3. Headways and hours are in `data/service.csv`, travel times in `sources/patterns.csv`.

## Next steps

- Find out which routes run today, and their real headway.
- Find the streets of route 37 in the decision of 2025.
- Add the buses to Arroyo Grande and Arroyo de Piedra.

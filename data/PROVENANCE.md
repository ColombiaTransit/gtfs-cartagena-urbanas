# Where the data comes from

| Source | What | Rights |
|---|---|---|
| [Mapatón Cartagena 2019](https://doi.org/10.57924/TOHB9A) (*Mapping urban transport in Cartagena*, C. Erik Vergel Tovar, Universidad de los Andes) | Lines, travel times and headways of the buses, recorded with phones in June and July 2019. `GTFS data Cartagena.rar`, MD5 ff3a8a66f4f8ada513625184b4593aaf | CC0 1.0 |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), export of November 2026 in `sources/osm/` | Streets, one-way streets and names | ODbL |
| [gtfs-cartagena](https://github.com/ColombiaTransit/gtfs-cartagena), December 2026 | Street stops of Transcaribe, in `sources/transcaribe_stops.csv` | see that repository |
| DATT list of [November 2020](https://www.eluniversal.com.co/cartagena/nuevas-rutas-de-buses-son-solo-17-las-autorizadas-xh3801099) | Route numbers and names | facts from the news |
| Study for Transcaribe of 2021 (*Informe Estudio Transcaribe 2021*) | Companies and the hours in which buses were seen | facts from a public report |
| DATT, [route 47](https://www.eluniversal.com.co/cartagena/2025/05/16/datt-reorganiza-ruta-47-en-la-boquilla-estos-son-los-cambios/), May 2025 | Branches, 130, 8 and 18 trips a day, hours | facts from the news |
| DATT, draft decision on [route 29A](https://mejoranormativa.cartagena.gov.co/sites/default/files/documentos/normativa/2025-09/Proyecto%20de%20Decreto.pdf), September 2025 | Streets | public document |
| DATT, technical report on [route 37B](https://mejoranormativa.cartagena.gov.co/sites/default/files/documentos/normativa/2025-10/INFORME%20TECNICO%20RUTA%2037B.pdf), October 2025 | Streets of both branches, headway, first bus, round trip | public document |
| Municipality, [route 30A](https://www.cartagena.gov.co/noticias/datt-reestructura-ruta-nuevo-bosque-calamares-para-mejorar-cobertura-beneficiar-mas-usuarios), Decreto 2121 of 2025 | Ciudadela de la Paz, hours, headway, length and time of a round trip | facts from the news |
| Decretos 2124 and 2127 of 2025, [route 37](https://www.eluniversal.com.co/cartagena/2025/10/14/coointracar-lanza-nueva-ruta-de-buses-en-cartagena-asi-quedaran-los-recorridos/) | Neighbourhoods on the new line | facts from the news |
| Decreto 016 of 2026, [fares](https://www.eluniversal.com.co/cartagena/2026/01/21/desde-esta-fecha-cambia-el-precio-del-pasaje-en-transcaribe-y-buses-urbanos-en-cartagena/) | Fares | facts from the news |

## Tables

- `routes.csv`, `agencies.csv`, `directions.csv`, `fares.csv`: names, companies, destinations and fares. Where several companies share a route, the agency is `TPC`. `hours_source` and `line_source` give the year of the source.
- `service.csv`: hours and headway per variant and day. `source` is the year, or `estimated`. The headway of 2019 is the average of both directions.
- `shapes.csv`: made by `scripts/build_lines.py` from `sources/mapaton_2019_lines.csv` and the steps in `sources/lines.csv`.
- `patterns.csv`, `stops.csv`: made by `scripts/make_tables.py`. `run_seconds` is the trip time in `sources/patterns.csv`, divided by distance.

## Lines of 2019 that were back to front

Mapatón stored most lines and their stops in the wrong order. The script compares every line with the one-way streets and turns it round when it runs against them. Before, most lines ran 80 to 95% of the one-way streets in the wrong direction; now 1 to 31%. What is left are mostly parallel lanes and roads that have changed. For Mapatón line C02 the names of the two directions were swapped.

| Route | Line of Mapatón |
|---|---|
| 15, 16, 20, 25 | C09, C18, C20, C03 |
| 29A, 29B, 30A | C05B, C05A, C05C |
| 31, 34, 36 | C15, C10, C04 |
| 37 | C04, with a new part between Villa Grande and the Bomba El Amparo; headway and speed of C07 |
| 37B | C17; by Crisanto Luque a combination of C17 and C05B |
| 38, 44 | C08, C11 |
| 46 | C02 and C13 (two starting points) |
| 47 | C12; Manzanillo C12 and C16; Puerto Rey C12 and the road network |
| Bayunca | C01 |

Not used: C06 (route 3, Ternera), C14 (Paraguay - Junín, closed) and C19 to C25 (Arjona, Turbaco, Turbana).

# galawan-ds: Data Science for the Galawan simulation

Galawan is a traffic and commute simulation of Lipa City and six neighbouring cities in Batangas
(main repository: `galawan`). Every simulation run can export its state as CSV files
(**Export CSV** button → `simulation/exports/<run>/`). This repository analyses those exports.

## Run it

```
pip install -r requirements.txt
python analysis.py data            # every run folder inside data/
python analysis.py data/<run>      # one run
```

Charts and a `REPORT.md` per run are written to `reports/<run>/`.

## What the exports contain

| File | One row per | Used for |
|---|---|---|
| `area_samples.csv` | sample of the focus area over time | speed, stopped share, waiting passengers |
| `trips.csv` | finished passenger trip | wait / ride time, fares, trips by hour |
| `vehicles.csv` | vehicle | driver level (1–5) and behaviour counts |
| `accidents.csv` | accident | causes, impact speed vs casualties |
| `signals.csv` | traffic-light junction | delay in vehicle-hours |
| `population_people.csv` | commuter agent (1 agent = 40 people) | mode share |
| `stops.csv` | stop / terminal | busiest boardings |
| `events.csv`, `population_sites.csv`, `flow_queues.csv`, `closures.csv` | log / sites / queues / closed roads | raw material for further analysis |

## Data sources behind the simulation

PSA 2024 census (Lipa 387,392), LTO 2024 registrations (14.56 M nationally), OpenStreetMap (ODbL),
SakaySaan jeepney routes and fares, LTFRB fare matrix, ERIA 2018 vehicle ownership.
The simulation output is **simulated behaviour**, not field measurement: read every number as
"what the model does under these assumptions". See `docs/DATA_SOURCES.md` in the main repository.

"""Galawan data science report.

Reads one CSV export from the Galawan simulation (the "Export CSV" button writes a folder into
simulation/exports/<run>) and writes charts plus a markdown summary into reports/<run>/.

    python analysis.py data/<run>            # one run
    python analysis.py data                  # every run folder inside data/
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Galawan's dark UI palette
BG, CARD, TEXT, MUTE = "#1E2129", "#2A2E37", "#F2F3F5", "#9AA1AD"
AMBER, BLUE, RED, GREEN, PINK = "#FFB02E", "#6B63FF", "#F04B4B", "#3CC46E", "#FF1AB2"
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "axes.edgecolor": "#3E4350", "axes.labelcolor": MUTE,
    "xtick.color": MUTE, "ytick.color": MUTE, "text.color": TEXT, "axes.titlecolor": TEXT,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#2A2E37", "figure.dpi": 120, "savefig.bbox": "tight",
})


def load(run: Path, name: str) -> pd.DataFrame | None:
    f = run / f"{name}.csv"
    if not f.exists() or f.stat().st_size == 0:
        return None
    df = pd.read_csv(f)
    return df if len(df) else None


class Report:
    def __init__(self, run: Path, out: Path):
        self.run, self.out, self.lines, self.n = run, out, [f"# Galawan run report: {run.name}", ""], 0
        out.mkdir(parents=True, exist_ok=True)

    def save(self, fig, title: str, note: str = ""):
        self.n += 1
        name = f"{self.n:02d}_{title.lower().replace(' ', '_').replace('/', '_')}.png"
        fig.savefig(self.out / name)
        plt.close(fig)
        self.lines += [f"## {title}", "", f"![{title}]({name})", ""] + ([note, ""] if note else [])

    def text(self, *lines):
        self.lines += list(lines) + [""]

    def write(self):
        (self.out / "REPORT.md").write_text("\n".join(self.lines), encoding="utf-8")


def traffic_over_time(r: Report, area):
    if area is None:
        return
    t = area["time_s"] / 3600.0
    fig, ax = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
    ax[0].plot(t, area["avg_speed_kmh"], color=AMBER); ax[0].set_ylabel("avg speed km/h")
    ax[1].plot(t, area["stopped_pct"], color=RED); ax[1].set_ylabel("stopped %")
    ax[2].plot(t, area["waiting_passengers"], color=BLUE); ax[2].set_ylabel("waiting passengers")
    ax[2].set_xlabel("simulation time (h)")
    ax[0].set_title("Traffic in the focus area over time")
    r.save(fig, "Traffic over time",
           f"Average speed {area['avg_speed_kmh'].mean():.1f} km/h (lowest {area['avg_speed_kmh'].min():.1f}); "
           f"on average {area['stopped_pct'].mean():.1f}% of vehicles stopped.")


def passengers(r: Report, trips):
    if trips is None:
        return
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].hist(trips["wait_min"].dropna(), bins=30, color=AMBER)
    ax[0].set_title("Passenger wait"); ax[0].set_xlabel("minutes")
    by = trips.groupby("line_category")[["wait_min", "ride_min"]].mean().sort_values("ride_min")
    by.plot.barh(ax=ax[1], color=[AMBER, BLUE]); ax[1].set_title("Mean wait / ride by mode"); ax[1].set_xlabel("minutes")
    ax[1].legend(frameon=False)
    r.save(fig, "Passenger trips",
           f"{len(trips):,} finished trips. Median wait {trips['wait_min'].median():.1f} min, "
           f"median ride {trips['ride_min'].median():.1f} min, mean regular fare PHP {trips['fare_regular_php'].mean():.2f}.")
    if "finished_hour" in trips:
        fig, ax = plt.subplots(figsize=(10, 3.5))
        trips.groupby("finished_hour").size().plot.bar(ax=ax, color=AMBER)
        ax.set_title("Finished trips by hour of day"); ax.set_xlabel("hour"); ax.set_ylabel("trips")
        r.save(fig, "Trips by hour")


def drivers(r: Report, veh):
    if veh is None:
        return
    cars = veh[veh["driver_level"].notna()]
    if not len(cars):
        return
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    cars["driver_level"].value_counts().sort_index().plot.bar(ax=ax[0], color=AMBER)
    ax[0].set_title("Driver level (1 passive … 5 offensive)"); ax[0].set_xlabel("level")
    cols = [c for c in ["hard_brakes", "red_runs", "overtakes", "lane_changes"] if c in cars]
    cars.groupby("driver_level")[cols].mean().plot.bar(ax=ax[1], color=[RED, PINK, BLUE, GREEN][: len(cols)])
    ax[1].set_title("Behaviour per driver, by level"); ax[1].set_xlabel("level"); ax[1].legend(frameon=False)
    r.save(fig, "Driver behaviour",
           f"{len(cars):,} vehicles with drivers; {int(cars['crashed'].astype(str).str.lower().isin(['1', 'true']).sum())} crashed at export time.")


def accidents(r: Report, acc):
    if acc is None:
        r.text("## Accidents", "", "No accidents in this run.")
        return
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    acc["cause"].value_counts().head(8).sort_values().plot.barh(ax=ax[0], color=RED); ax[0].set_title("Accident causes")
    ax[1].scatter(acc["impact_kmh"], acc["casualties"], color=AMBER, alpha=.7)
    ax[1].set_title("Impact speed vs casualties"); ax[1].set_xlabel("impact km/h"); ax[1].set_ylabel("casualties")
    r.save(fig, "Accidents", f"{len(acc)} accidents, {int(acc['casualties'].sum())} casualties, "
                             f"mean impact {acc['impact_kmh'].mean():.0f} km/h.")


def signals(r: Report, sig):
    if sig is None:
        return
    top = sig.sort_values("delay_veh_h", ascending=False).head(10)
    fig, ax = plt.subplots(figsize=(10, 4))
    labels = top["main_road"].fillna("").astype(str) + " #" + top["node"].astype(str)
    ax.barh(labels[::-1], top["delay_veh_h"][::-1], color=AMBER)
    ax.set_title("Most delaying traffic lights"); ax.set_xlabel("total delay (vehicle-hours)")
    r.save(fig, "Signal delay", f"{len(sig)} signalised junctions; the worst holds {top['delay_veh_h'].iloc[0]:.1f} vehicle-hours of delay.")


def population(r: Report, ppl, stops):
    if ppl is not None and "mode" in ppl:
        w = ppl["represents"] if "represents" in ppl else 1
        share = (ppl.assign(w=w).groupby("mode")["w"].sum().sort_values(ascending=False))
        fig, ax = plt.subplots(figsize=(8, 4))
        (share / share.sum() * 100).sort_values().plot.barh(ax=ax, color=AMBER)
        ax.set_title("Mode share (weighted by real commuters)"); ax.set_xlabel("%")
        r.save(fig, "Mode share", f"{int(share.sum()):,} real commuters represented by {len(ppl):,} agents.")
    if stops is not None:
        top = stops.sort_values("trips_started", ascending=False).head(10)
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.barh(top["name"].astype(str)[::-1], top["trips_started"][::-1], color=BLUE)
        ax.set_title("Busiest stops (boardings)")
        r.save(fig, "Busiest stops")


def analyse(run: Path, reports: Path):
    r = Report(run, reports / run.name)
    found = sorted(p.stem for p in run.glob("*.csv"))
    r.text(f"CSV files found: {', '.join(found) if found else 'none'}")
    traffic_over_time(r, load(run, "area_samples"))
    passengers(r, load(run, "trips"))
    drivers(r, load(run, "vehicles"))
    accidents(r, load(run, "accidents"))
    signals(r, load(run, "signals"))
    population(r, load(run, "population_people"), load(run, "stops"))
    r.write()
    print(f"{run.name}: {r.n} charts -> {r.out / 'REPORT.md'}")


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    runs = [root] if any(root.glob("*.csv")) else sorted(p for p in root.iterdir() if p.is_dir() and any(p.glob("*.csv")))
    if not runs:
        sys.exit(f"No CSV exports found in {root}. Copy a folder from galawan/simulation/exports into data/.")
    for run in runs:
        analyse(run, Path("reports"))

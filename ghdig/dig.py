"""Run every query in sql/ against one month of GitHub events and write the report data.

    python -m ghdig.dig --hours work/hours --month 202611                       # local DuckDB, free
    python -m ghdig.dig --engine emulator --endpoint http://localhost:9050 --project test --hours work/hours --month 202611
    python -m ghdig.dig --engine bigquery --project YOUR_PROJECT --month 202410 --max-gb 50    # real data, costs money
"""
from __future__ import annotations

import argparse
import datetime as dt
import decimal
import json
import time
from pathlib import Path

from .engines import BigQueryEngine, DuckDBEngine, render, sql_files

ROOT = Path(__file__).resolve().parents[1]


def plain(v):
    if isinstance(v, (dt.datetime, dt.date)):
        return v.isoformat()
    if isinstance(v, decimal.Decimal):
        return float(v)
    return v


def dig(engine, month: str, folder: Path = ROOT / "sql") -> dict:
    out = {"engine": engine.name, "month": month, "queries": {}, "sql": {}}
    for f in sql_files(folder):
        out["sql"][f.stem] = f.read_text()  # the page shows the query as written
        sql = render(f.read_text(), month)
        t0 = time.perf_counter()
        rows = engine.query(sql)
        out["queries"][f.stem] = {"title": sql.splitlines()[0].lstrip("- ").strip(), "seconds": round(time.perf_counter() - t0, 3),
                                  "rows": [{k: plain(v) for k, v in r.items()} for r in rows]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--engine", choices=["duckdb", "emulator", "bigquery"], default="duckdb")
    ap.add_argument("--hours", help="folder of GH Archive hourly files (*.json.gz)")
    ap.add_argument("--month", required=True, help="YYYYMM, the githubarchive.month table")
    ap.add_argument("--project", default="test")
    ap.add_argument("--endpoint", default="http://localhost:9050")
    ap.add_argument("--max-gb", type=float, default=0.0, help="real BigQuery only: the most data a query may read")
    ap.add_argument("--db", help="duckdb only: keep the table in this database file instead of memory (for real data)")
    ap.add_argument("--memory-limit", help="duckdb only: e.g. 16GB")
    ap.add_argument("--label", default="")
    ap.add_argument("--out", default="site/report.json")
    a = ap.parse_args()
    t0 = time.perf_counter()
    if a.engine == "duckdb":
        eng = DuckDBEngine(a.hours, a.month, db=a.db, memory_limit=a.memory_limit)
        loaded = {"files": eng.files, "events": eng.rows, "load_seconds": round(time.perf_counter() - t0, 2)}
    elif a.engine == "emulator":
        eng = BigQueryEngine(a.project, endpoint=a.endpoint, hours=a.hours, month=a.month)
        loaded = {"load_seconds": round(time.perf_counter() - t0, 2)}
    else:
        eng = BigQueryEngine(a.project, max_gb=a.max_gb)
        loaded = {}
    rep = dig(eng, a.month)
    rep.update(loaded=loaded, label=a.label, total_seconds=round(time.perf_counter() - t0, 2))
    Path(a.out).write_text(json.dumps(rep, indent=1))
    print(f"{len(rep['queries'])} queries on {a.engine} in {rep['total_seconds']} s -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

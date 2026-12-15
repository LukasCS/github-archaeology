"""Re-measure the README numbers: make the larger sample, run all queries on DuckDB, compare with the truth.

    python tools/prove.py          # about 1 minute; writes tools/prove-result.json and work/sample-report.json

Every number it gives is about made-up events. The page (site/report.json) shows real GH Archive data and is left
alone; for real data see "Run it on real data" in the README.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import sqlglot  # noqa: E402

from ghdig.check import compare  # noqa: E402
from ghdig.dig import dig  # noqa: E402
from ghdig.engines import DuckDBEngine  # noqa: E402
from ghdig.sample import make_sample  # noqa: E402

LABEL = ("Made-up sample data: a month of invented GitHub users, repositories and events in the GH Archive layout. "
         "These numbers test the queries; they say nothing about real GitHub.")


def main() -> int:
    hours = ROOT / "work" / "hours-large"
    shutil.rmtree(hours, ignore_errors=True)
    t0 = time.perf_counter()
    truth = make_sample(hours, users=6000, repos=1200, days=30, seed=24)
    made_s = round(time.perf_counter() - t0, 1)
    size = sum(f.stat().st_size for f in hours.glob("*.json.gz"))
    t1 = time.perf_counter()
    eng = DuckDBEngine(str(hours), "202611")
    load_s = round(time.perf_counter() - t1, 2)
    rep = dig(eng, "202611")
    rep.update(label=LABEL, source="made-up sample (ghdig/sample.py, 6,000 users, 1,200 repositories, seed 24)",
               loaded={"files": eng.files, "events": eng.rows, "load_seconds": load_s},
               sql={f: open(ROOT / "sql" / f"{f}.sql").read() for f in rep["queries"]})
    (ROOT / "work" / "sample-report.json").write_text(json.dumps(rep, indent=1))
    checks = compare(rep, truth)
    out = {
        "events": truth["events"], "users": truth["users"], "repositories": truth["repos"], "hourly_files": truth["files"],
        "gzip_mb": round(size / 1e6, 1), "loaded_events": eng.rows, "load_seconds": load_s,
        "query_seconds": {k: v["seconds"] for k, v in rep["queries"].items()},
        "all_queries_seconds": round(sum(v["seconds"] for v in rep["queries"].values()), 2),
        "checks_passed": f"{sum(ok for ok, _ in checks)} of {len(checks)}", "checks": [t for _, t in checks],
        "planted_revived_found": f"{len(set(truth['planted_revived']) & {r['repo'] for r in rep['queries']['05_dug_up']['rows']})} of {len(truth['planted_revived'])}",
        "sample_seconds": made_s, "duckdb": duckdb.__version__, "sqlglot": sqlglot.__version__,
        "python": platform.python_version(), "cores": os.cpu_count(),
    }
    (ROOT / "tools" / "prove-result.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(f"{k}: {v}")
    return 0 if all(ok for ok, _ in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

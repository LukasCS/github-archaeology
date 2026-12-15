"""Make a month of made-up GitHub events in the GH Archive hourly layout, run every BigQuery SQL query in sql/
on it with the local DuckDB engine, and compare each result with the counts the generator wrote.

    python tools/see_it_run.py          # about 15 seconds; exit 0 means every check passed

This runs on made-up events only. It shows the queries and the loader work, not what happens on real GitHub.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ghdig.check import compare  # noqa: E402
from ghdig.dig import dig  # noqa: E402
from ghdig.engines import COLUMNS, DuckDBEngine, render, sql_files  # noqa: E402
from ghdig.sample import make_sample  # noqa: E402

results: list[tuple[bool, str]] = []


def check(ok, text):
    results.append((bool(ok), text))
    print(f"{'PASS' if ok else 'FAIL'}  {text}", flush=True)


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="gh-check-"))
    t0 = time.perf_counter()
    try:
        truth = make_sample(work / "hours", seed=24)
        print(f"made {truth['events']:,} events by {truth['users']:,} invented users in {truth['repos']} invented "
              f"repositories, {truth['files']} hourly files", flush=True)
        eng = DuckDBEngine(str(work / "hours"), "202611")
        cols = [r[0] for r in eng.con.execute('DESCRIBE githubarchive.month."202611"').fetchall()]
        check(eng.rows == truth["events"] and sorted(cols) == sorted(COLUMNS),
              f"loaded {eng.rows:,} events from {eng.files} hourly files into githubarchive.month.202611 with the "
              f"BigQuery table's {len(cols)} columns")
        files = sql_files(ROOT / "sql")
        bq_only = all("`githubarchive.month.{month}`" in f.read_text() for f in files)
        translated = [eng.translate(render(f.read_text(), "202611")) for f in files]
        check(bq_only and len(translated) == len(files) == 7,
              f"all {len(files)} queries are BigQuery SQL on `githubarchive.month.{{month}}` and translate to DuckDB")
        rep = dig(eng, "202611")
        for ok, text in compare(rep, truth):
            check(ok, text)
        rep["label"] = "Made-up sample data from tools/see_it_run.py."
        out = work / "report.json"
        out.write_text(json.dumps(rep))
        node = shutil.which("node")
        if node:
            js = f"""const fs=require('fs');const els={{}};global.document={{getElementById:(i)=>els[i]||(els[i]={{innerHTML:'',textContent:'',hidden:true}})}};
const d=JSON.parse(fs.readFileSync({json.dumps(str(out))}));global.fetch=()=>Promise.resolve({{json:()=>Promise.resolve(d)}});
require({json.dumps(str(ROOT / 'site' / 'app.js'))});setTimeout(()=>{{const empty=Object.entries(els).filter(([k,v])=>!(v.innerHTML||v.textContent));console.log(Object.keys(els).length, empty.length)}},200);"""
            res = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=60)
            n, empty = (res.stdout.split() + ["0", "1"])[:2]
            check(res.returncode == 0 and int(n) >= 9 and empty == "0",
                  f"the report page script fills all {n} parts of the page from report.json (Node, no browser)")
        else:
            print("SKIP  report page script: node not found")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    passed = sum(ok for ok, _ in results)
    print(f"\n{passed} of {len(results)} checks passed in {time.perf_counter() - t0:.0f} s")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

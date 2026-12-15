"""Check a report made from real GH Archive hourly files against a count made without SQL.

    python tools/check_real.py --hours data/202409 --report site/report.json

Plain Python reads every hourly file line by line and counts events by type, events from bot accounts (logins
ending in [bot]), distinct actors and repositories per type, and stars (WatchEvent) per repository. These are
compared with the results of 01_event_mix.sql and 03_most_starred.sql in the report. DuckDB and sqlglot are not
used here. Exits 0 only when everything is equal. Uses several processes (--workers, default 8).
"""
from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path


def count(path: str) -> dict:
    events, bots, stars = Counter(), Counter(), Counter()
    actors, repos = defaultdict(set), defaultdict(set)
    star_people = defaultdict(set)
    lines = 0
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            lines += 1
            e = json.loads(line)
            t, login, repo = e["type"], (e.get("actor") or {}).get("login"), (e.get("repo") or {}).get("name")
            events[t] += 1
            bots[t] += bool(login and login.endswith("[bot]"))
            actors[t].add(login)
            repos[t].add(repo)
            if t == "WatchEvent":
                stars[repo] += 1
                star_people[repo].add(login)
    return {"lines": lines, "events": events, "bots": bots, "actors": actors, "repos": repos, "stars": stars,
            "star_people": star_people}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", required=True)
    ap.add_argument("--report", default="site/report.json")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    t0 = time.perf_counter()
    files = sorted(glob.glob(os.path.join(a.hours, "*.json.gz")))
    lines, events, bots, stars = 0, Counter(), Counter(), Counter()
    actors, repos, star_people = defaultdict(set), defaultdict(set), defaultdict(set)
    with Pool(a.workers) as pool:
        for part in pool.imap_unordered(count, files):
            lines += part["lines"]
            events.update(part["events"])
            bots.update(part["bots"])
            stars.update(part["stars"])
            for k, v in part["actors"].items():
                actors[k] |= v
            for k, v in part["repos"].items():
                repos[k] |= v
            for k, v in part["star_people"].items():
                star_people[k] |= v
    print(f"read {lines:,} events from {len(files)} hourly files in {time.perf_counter() - t0:.1f} s, without SQL")
    rep = json.loads(Path(a.report).read_text())
    ok = True

    def check(same: bool, text: str) -> None:
        nonlocal ok
        ok &= same
        print(f"{'PASS' if same else 'FAIL'}  {text}")

    loaded = rep.get("loaded", {}).get("events")
    check(loaded == lines, f"events loaded into the table: {loaded:,}, counted here: {lines:,}")
    mix = {r["type"]: r for r in rep["queries"]["01_event_mix"]["rows"]}
    check({t: r["events"] for t, r in mix.items()} == dict(events), f"events by type: {len(events)} types equal")
    check({t: r["bot_events"] for t, r in mix.items()} == dict(bots),
          f"bot events by type equal ({sum(bots.values()):,} in all)")
    check({t: r["actors"] for t, r in mix.items()} == {t: len(v - {None}) for t, v in actors.items()},
          "distinct actors by type equal")
    check({t: r["repos"] for t, r in mix.items()} == {t: len(v - {None}) for t, v in repos.items()},
          "distinct repositories by type equal")
    top = sorted(stars.items(), key=lambda x: (-x[1], x[0]))[:20]
    got = [(r["repo"], r["stars"], r["people"]) for r in rep["queries"]["03_most_starred"]["rows"]]
    mine = [(name, n, len(star_people[name] - {None})) for name, n in top]
    check(got == mine, f"top 20 starred repositories, stars and people equal (first: {mine[0][0]}, {mine[0][1]:,} stars)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

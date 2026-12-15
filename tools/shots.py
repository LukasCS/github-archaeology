"""Draw the README pictures from site/report.json and shots/see_it_run.txt (real outputs of the sample runs).

    python tools/shots.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from textshot import text_png  # noqa: E402

A, B = "#2f6f9f", "#c0563a"
NOTE = "Made-up sample: invented users and repositories in the GH Archive layout. It tests the queries, not real GitHub."
DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def fig(title):
    f = plt.figure(figsize=(12.8, 8.0), dpi=100)
    f.suptitle(title, size=14)
    f.text(0.02, 0.015, NOTE, size=10, color="#555")
    return f


def main() -> int:
    d = json.loads((ROOT / "site/report.json").read_text())
    q = {k: v["rows"] for k, v in d["queries"].items()}
    out = ROOT / "shots"
    text_png((out / "see_it_run.txt").read_text(), str(out / "1-see-it-run.png"), "python tools/see_it_run.py  (112,159 made-up events)")

    f = fig(f"02_push_clock.sql: commits by people per weekday and hour (UTC), {d['loaded']['events']:,} sample events")
    ax = f.add_axes([0.07, 0.12, 0.86, 0.72])
    grid = [[0] * 24 for _ in range(7)]
    for r in q["02_push_clock"]:
        grid[r["weekday"] - 1][r["hour"]] = r["commits"]
    im = ax.imshow(grid, cmap="Blues", aspect="auto")
    ax.set_yticks(range(7), DAYS); ax.set_xticks(range(24), [str(h) for h in range(24)]); ax.set_xlabel("hour (UTC)")
    f.colorbar(im, ax=ax, fraction=0.03, label="commits")
    f.savefig(out / "2-push-clock.png"); plt.close(f)

    dug = q["05_dug_up"][::-1]
    f = fig("05_dug_up.sql: repositories silent 14 days or more, then active again (all 12 planted ones found)")
    ax = f.add_axes([0.25, 0.1, 0.7, 0.8])
    ax.barh([r["repo"] for r in dug], [r["silent_days"] for r in dug], color=A)
    for i, r in enumerate(dug):
        ax.text(r["silent_days"] + 0.1, i, f"{r['silent_days']:.1f} days, back {r['came_back'][:10]}", va="center", size=9)
    ax.set_xlabel("longest silence in days"); ax.set_xlim(0, max(r["silent_days"] for r in dug) * 1.35)
    f.savefig(out / "3-dug-up.png"); plt.close(f)

    f = fig("04_merge_time.sql and 06_commit_words.sql on the sample")
    ax = f.add_axes([0.07, 0.12, 0.38, 0.74])
    m = q["04_merge_time"]
    ax.bar([r["waited"] for r in m], [r["pull_requests"] for r in m], color=A)
    ax.set_title("merged pull requests by waiting time"); ax.tick_params(axis="x", labelsize=9)
    ax2 = f.add_axes([0.57, 0.12, 0.38, 0.74])
    w = q["06_commit_words"][::-1]
    ax2.barh([r["first_word"] for r in w], [r["by_people"] for r in w], color=A, label="people")
    ax2.barh([r["first_word"] for r in w], [r["by_bots"] for r in w], left=[r["by_people"] for r in w], color=B, label="bots")
    ax2.set_title("first word of commit messages"); ax2.legend(loc="lower right")
    f.savefig(out / "4-merge-and-commits.png"); plt.close(f)

    from ghdig.engines import DuckDBEngine
    sql = (ROOT / "sql" / "04_merge_time.sql").read_text()
    duck = DuckDBEngine.translate(None, sql.replace("{month}", "202611"))
    text = ("BigQuery SQL as written (sql/04_merge_time.sql, first lines):\n\n" + "\n".join(sql.splitlines()[:12]) +
            "\n\nThe same query after sqlglot translates it for the local DuckDB stand-in:\n\n" + duck[:900])
    text_png(text, str(out / "5-sql-translation.png"), "One query, two engines")
    print("wrote", ", ".join(sorted(p.name for p in out.glob("*.png"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

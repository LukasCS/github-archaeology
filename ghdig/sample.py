"""Make a month of made-up GitHub activity in the GH Archive hourly file layout, plus the true counts.

    python -m ghdig.sample --out work/hours          # 30 days, 720 files named 2026-11-01-0.json.gz ...

GH Archive (gharchive.org) publishes every public GitHub event as one gzipped JSON-lines file per hour, and the
same events as BigQuery tables. This sample copies that layout and those field names, but every user, repository,
commit message and number in it is invented, so the results say nothing about real GitHub. It exists to test the
queries before they run on real data.

Planted on purpose, so the queries have something to find: a few repositories go silent for weeks and then come
back, a few bot accounts (logins ending in [bot]) push dependency updates around the clock, and pull requests and
issues are closed after a delay that differs by repository size.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

START = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
SYL = ["ka", "ro", "mi", "zen", "tor", "lu", "vex", "na", "qui", "pa", "dor", "fi", "sel", "ba", "ry", "um", "eko", "tal"]
WORDS = ["parser", "cache", "widget", "loader", "router", "sketch", "atlas", "forge", "relay", "ledger", "orbit", "quill"]
PREFIXES = [("fix", 30), ("feat", 22), ("docs", 10), ("chore", 12), ("refactor", 8), ("test", 7), ("update", 6), ("wip", 5)]
BOTS = ["tidy-deps[bot]", "label-helper[bot]", "nightly-build[bot]"]


def name(rng: random.Random, parts: int) -> str:
    return "".join(rng.choice(SYL) for _ in range(parts)) + str(rng.randint(1, 99))


def iso(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class Archive:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.hours: dict[str, list[str]] = defaultdict(list)
        self.next_id = 30_000_000_000
        self.times: dict[str, list[dt.datetime]] = defaultdict(list)
        self.truth = {"events": 0, "types": Counter(), "stars": Counter(), "bot_events": Counter(), "prefixes": Counter(),
                      "commits": 0, "merged_prs": 0, "merge_hours": Counter(), "closed_issues": 0}

    def emit(self, t: dt.datetime, etype: str, actor: dict, repo: dict, payload: dict) -> None:
        self.next_id += self.rng.randint(1, 40)
        ev = {"id": str(self.next_id), "type": etype, "actor": actor, "repo": repo, "payload": payload,
              "public": True, "created_at": iso(t)}
        if repo.get("org"):
            ev["org"] = repo["org"]
        ev["repo"] = {k: v for k, v in repo.items() if k != "org"}
        self.hours[t.strftime("%Y-%m-%d-") + str(t.hour)].append(json.dumps(ev, separators=(",", ":")))
        tr = self.truth
        tr["events"] += 1
        self.times[ev["repo"]["name"]].append(dt.datetime.strptime(ev["created_at"], "%Y-%m-%dT%H:%M:%SZ"))
        tr["types"][etype] += 1
        if actor["login"].endswith("[bot]"):
            tr["bot_events"][etype] += 1
        if etype == "WatchEvent":
            tr["stars"][ev["repo"]["name"]] += 1
        if etype == "PushEvent":
            for c in payload["commits"]:
                tr["commits"] += 1
                tr["prefixes"][c["message"].split(":")[0].split(" ")[0].lower()] += 1

    def write(self, out: Path) -> int:
        out.mkdir(parents=True, exist_ok=True)
        for hour, lines in sorted(self.hours.items()):
            lines.sort(key=lambda s: json.loads(s)["created_at"])
            with gzip.open(out / f"{hour}.json.gz", "wt") as f:
                f.write("\n".join(lines) + "\n")
        return len(self.hours)


def make_sample(out: Path, users: int = 1500, repos: int = 300, days: int = 30, seed: int = 24) -> dict:
    rng = random.Random(seed)
    arc = Archive(rng)
    end = START + dt.timedelta(days=days)

    people = []
    for i in range(users):
        login = name(rng, rng.randint(2, 3))
        people.append({"id": 1000 + i, "login": login, "gravatar_id": "", "url": f"https://api.github.com/users/{login}",
                       "avatar_url": f"https://avatars.githubusercontent.com/u/{1000 + i}?", "_tz": rng.choice([-5, -3, 0, 1, 3, 8, 9])})
    bots = [{"id": 900 + i, "login": b, "gravatar_id": "", "url": f"https://api.github.com/users/{b}",
             "avatar_url": f"https://avatars.githubusercontent.com/in/{900 + i}?", "_tz": 0} for i, b in enumerate(BOTS)]
    clean = lambda a: {k: v for k, v in a.items() if not k.startswith("_")}  # noqa: E731

    projects = []
    for i in range(repos):
        owner = rng.choice(people)
        rname = f"{owner['login']}/{rng.choice(WORDS)}-{name(rng, 1)}"
        weight = rng.paretovariate(1.3)
        team = rng.sample(people, min(users, 1 + int(min(weight, 40) * rng.uniform(1, 3))))
        projects.append({"repo": {"id": 500000 + i, "name": rname, "url": f"https://api.github.com/repos/{rname}"},
                         "weight": weight, "team": team, "issues": 0, "prs": 0, "revived": False, "bots": rng.random() < 0.25})
    # A few projects go quiet for at least two weeks and then come back: the "dug up" repositories.
    for p in rng.sample(projects, 12):
        p["revived"] = True
        p["quiet_from"] = START + dt.timedelta(days=rng.uniform(1, 5))
        p["quiet_to"] = p["quiet_from"] + dt.timedelta(days=rng.uniform(15, 20))
    revived = sorted(p["repo"]["name"] for p in projects if p["revived"])

    def quiet(p, t):
        return p["revived"] and p["quiet_from"] <= t < p["quiet_to"]

    def when(person, day):
        local = rng.gauss(14, 4) if rng.random() < 0.8 else rng.uniform(0, 24)
        return START + dt.timedelta(days=day, hours=(local - person["_tz"]) % 24, minutes=rng.uniform(0, 59))

    for p in projects:
        repo = p["repo"]
        events_per_day = min(150, 4 * p["weight"])
        for day in range(days):
            for _ in range(int(rng.expovariate(1 / events_per_day)) + (1 if rng.random() < 0.3 else 0)):
                who = rng.choice(p["team"]) if rng.random() < 0.85 else rng.choice(people)
                t = when(who, day)
                if t >= end or quiet(p, t):
                    continue
                if p["revived"] and t >= p["quiet_to"] and rng.random() < 0.5:  # comes back with a burst
                    t = p["quiet_to"] + dt.timedelta(hours=rng.uniform(0, 72))
                    if t >= end:
                        continue
                kind = rng.choices(["push", "star", "fork", "issue", "comment", "pr", "branch", "release"],
                                   weights=[40, 18, 4, 8, 14, 10, 5, 1])[0]
                actor = clean(who)
                if kind == "push":
                    commits = [{"sha": f"{rng.getrandbits(160):040x}", "author": {"email": f"{who['login']}@example.invalid", "name": who["login"]},
                                "message": f"{rng.choices([x for x, _ in PREFIXES], [w for _, w in PREFIXES])[0]}: {rng.choice(WORDS)} {rng.choice(['tweak', 'change', 'cleanup', 'step'])}",
                                "distinct": True, "url": f"{repo['url']}/commits/x"} for _ in range(rng.choice([1, 1, 1, 2, 3, 5]))]
                    arc.emit(t, "PushEvent", actor, repo, {"push_id": rng.getrandbits(40), "size": len(commits),
                                                            "distinct_size": len(commits), "ref": "refs/heads/main", "commits": commits})
                elif kind == "star":
                    arc.emit(t, "WatchEvent", clean(rng.choice(people)), repo, {"action": "started"})
                elif kind == "fork":
                    arc.emit(t, "ForkEvent", actor, repo, {"forkee": {"id": rng.getrandbits(30), "full_name": f"{who['login']}/{repo['name'].split('/')[1]}"}})
                elif kind == "issue":
                    p["issues"] += 1
                    num = p["issues"]
                    arc.emit(t, "IssuesEvent", actor, repo, {"action": "opened", "issue": {"number": num, "created_at": iso(t), "title": "something to look at"}})
                    if rng.random() < 0.6:
                        close = t + dt.timedelta(hours=rng.lognormvariate(3.0 if p["weight"] > 5 else 4.2, 1.1))
                        if close < end and not quiet(p, close):
                            arc.emit(close, "IssuesEvent", clean(rng.choice(p["team"])), repo,
                                     {"action": "closed", "issue": {"number": num, "created_at": iso(t), "closed_at": iso(close)}})
                            arc.truth["closed_issues"] += 1
                elif kind == "comment":
                    arc.emit(t, "IssueCommentEvent", actor, repo, {"action": "created", "issue": {"number": max(1, p["issues"])},
                                                                    "comment": {"id": rng.getrandbits(32)}})
                elif kind == "pr":
                    p["prs"] += 1
                    num = p["prs"]
                    pr = {"number": num, "created_at": iso(t), "merged": False, "merged_at": None}
                    arc.emit(t, "PullRequestEvent", actor, repo, {"action": "opened", "number": num, "pull_request": dict(pr)})
                    if rng.random() < 0.7:
                        done = t + dt.timedelta(hours=rng.lognormvariate(2.0 if p["weight"] > 5 else 3.5, 1.2))
                        merged = rng.random() < 0.8
                        if done < end and not quiet(p, done):
                            closed = dict(pr, merged=merged, merged_at=iso(done) if merged else None, closed_at=iso(done))
                            arc.emit(done, "PullRequestEvent", clean(rng.choice(p["team"])), repo,
                                     {"action": "closed", "number": num, "pull_request": closed})
                            if merged:
                                arc.truth["merged_prs"] += 1
                                # Whole minutes between the two written times, as TIMESTAMP_DIFF(..., MINUTE) counts them.
                                h = ((dt.datetime.strptime(iso(done), "%Y-%m-%dT%H:%M:%SZ")
                                      - dt.datetime.strptime(iso(t), "%Y-%m-%dT%H:%M:%SZ")).total_seconds() // 60) / 60
                                arc.truth["merge_hours"]["under 1 hour" if h < 1 else "1 to 24 hours" if h < 24
                                                         else "1 to 7 days" if h < 168 else "over 7 days"] += 1
                elif kind == "branch":
                    arc.emit(t, "CreateEvent", actor, repo, {"ref_type": "branch", "ref": f"topic-{rng.randint(1, 999)}"})
                else:
                    arc.emit(t, "ReleaseEvent", actor, repo, {"action": "published", "release": {"tag_name": f"v0.{rng.randint(1, 30)}.0"}})
        if p["bots"]:  # dependency bots push at any hour, every day
            bot = rng.choice(bots)
            for day in range(days):
                for _ in range(rng.randint(0, 3)):
                    t = START + dt.timedelta(days=day, hours=rng.uniform(0, 24))
                    if quiet(p, t):
                        continue
                    arc.emit(t, "PushEvent", clean(bot), repo, {"push_id": rng.getrandbits(40), "size": 1, "distinct_size": 1,
                             "ref": "refs/heads/deps", "commits": [{"sha": f"{rng.getrandbits(160):040x}",
                             "author": {"email": "bot@example.invalid", "name": bot["login"]},
                             "message": f"chore: bump {rng.choice(WORDS)} from 1.{rng.randint(0, 9)} to 1.{rng.randint(10, 19)}",
                             "distinct": True, "url": f"{repo['url']}/commits/x"}]})

    files = arc.write(out)
    tr = arc.truth
    # Repositories with a silence of 14 days or more between two events, counted here from the event times.
    gaps = {}
    for rname, ts in arc.times.items():
        ts.sort()
        g = max(((b - a).total_seconds() / 86400 for a, b in zip(ts, ts[1:])), default=0)
        if g >= 14:
            gaps[rname] = round(g, 3)
    truth = {"events": tr["events"], "types": dict(tr["types"]), "bot_events": dict(tr["bot_events"]),
             "top_stars": dict(sorted(tr["stars"].items(), key=lambda kv: (-kv[1], kv[0]))[:20]),
             "starred_repos": len(tr["stars"]), "commits": tr["commits"], "prefixes": dict(tr["prefixes"]),
             "merged_prs": tr["merged_prs"], "merge_hours": dict(tr["merge_hours"]), "closed_issues": tr["closed_issues"],
             "planted_revived": revived, "silent_14_days": gaps, "files": files, "users": users, "repos": repos, "days": days, "seed": seed}
    (out.parent / "truth.json").write_text(json.dumps(truth, indent=1, sort_keys=True))
    return truth


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="work/hours")
    ap.add_argument("--users", type=int, default=1500)
    ap.add_argument("--repos", type=int, default=300)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--seed", type=int, default=24)
    a = ap.parse_args()
    t = make_sample(Path(a.out), a.users, a.repos, a.days, a.seed)
    print(f"wrote {t['events']:,} events in {t['files']} hourly files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

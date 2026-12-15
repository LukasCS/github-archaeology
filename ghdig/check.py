"""Compare what the queries found with the counts the sample generator wrote while making the events."""
from __future__ import annotations


def compare(rep: dict, truth: dict) -> list[tuple[bool, str]]:
    q = {k: v["rows"] for k, v in rep["queries"].items()}
    out: list[tuple[bool, str]] = []

    mix = {r["type"]: r["events"] for r in q["01_event_mix"]}
    out.append((mix == truth["types"], f"event mix: {sum(mix.values()):,} events in {len(mix)} types, every type count "
                                        f"equal to the generator's"))
    bots = {r["type"]: r["bot_events"] for r in q["01_event_mix"] if r["bot_events"]}
    out.append((bots == truth["bot_events"], f"bot events (logins ending in [bot]): {sum(bots.values()):,}, equal to the generator's"))

    stars = {r["repo"]: r["stars"] for r in q["03_most_starred"]}
    top = sorted(truth["top_stars"].items(), key=lambda kv: -kv[1])
    out.append((len(stars) == 20 and stars == dict(top), "most starred: the same 20 repositories with the same star counts"))

    merge = {r["waited"]: r["pull_requests"] for r in q["04_merge_time"]}
    out.append((merge == truth["merge_hours"] and sum(merge.values()) == truth["merged_prs"],
                f"merge time: {sum(merge.values()):,} merged pull requests, all 4 waiting-time groups equal"))

    dug = {r["repo"]: r["silent_days"] for r in q["05_dug_up"]}
    planted = set(truth["planted_revived"])
    out.append((dug == truth["silent_14_days"] and planted <= set(dug),
                f"dug up: {len(dug)} repositories silent 14+ days and then active again, the same repositories and "
                f"silent days as the generator; all {len(planted)} planted ones found"))

    words = {r["first_word"]: r["by_people"] + r["by_bots"] for r in q["06_commit_words"]}
    out.append((words == truth["prefixes"] and sum(words.values()) == truth["commits"],
                f"commit words: {sum(words.values()):,} commit messages unpacked from the JSON payload, all "
                f"{len(words)} first-word counts equal"))

    clock = q["02_push_clock"]
    people = truth["commits"] - sum(r["by_bots"] for r in q["06_commit_words"])
    out.append((sum(r["commits"] for r in clock) == people and len(clock) <= 7 * 24
                and all(1 <= r["weekday"] <= 7 and 0 <= r["hour"] <= 23 for r in clock),
                f"push clock: {people:,} commits by people spread over {len(clock)} weekday-and-hour cells"))

    closed = sum(r["closed_issues"] for r in q["07_issue_close_time"])
    out.append((closed == truth["closed_issues"], f"issue close time: {closed:,} closed issues, equal to the generator's"))
    return out

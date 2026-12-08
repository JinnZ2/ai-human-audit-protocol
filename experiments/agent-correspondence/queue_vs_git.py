"""written by: Claude (claude-opus-5-5, configured) · agent-correspondence experiment, step 1b · 2026-12-08 · co-authored, CC0
Second timeline: Muse's QUEUE.md (human/agent-written log) against the git timeline from extract.py.
usage: python3 -I queue_vs_git.py <QUEUE.md> <events.jsonl>
QUEUE line rule: "- YYYY-MM-DD HH:MM (who): text" (dated, timed); "- YYYY-MM-DD next order..." (dated, no time)
Each WO id in a line is a mention. Compares per WO: first QUEUE mention vs first git order/return file.
Times: QUEUE times are taken as America/Chicago local (the file says CST); git times carry their offset.
States per WO: BOTH | QUEUE_ONLY (log mentions, no file in git) | GIT_ONLY (files, never logged)."""
import json, re, sys, collections
from datetime import datetime, timedelta, timezone
WO = re.compile(r"WO-[A-Za-z0-9]+")
LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2})(?: (\d{1,2}:\d{2}))? \(([^)]*)\)")
CST = timezone(timedelta(hours=-6))

def queue(path):
    out = []
    for i, l in enumerate(open(path, encoding="utf-8"), 1):
        m = LINE.match(l)
        if not m:
            continue
        d, t, who = m.groups()
        ts = datetime.fromisoformat(f"{d}T{t or '00:00'}").replace(tzinfo=CST) if t else None
        for w in set(WO.findall(l)):
            out.append({"line": i, "date": d, "ts": ts, "who": who, "wo": w.rstrip("-")})
    return out

def main(qpath, epath):
    q = queue(qpath)
    ev = [json.loads(l) for l in open(epath)]
    git = collections.defaultdict(list)
    for e in ev:
        if e["kind"] in ("order", "return"):
            for w in e["wo"]:
                git[w].append(datetime.fromisoformat(e["ts"]))
    qw = collections.defaultdict(list)
    for r in q:
        qw[r["wo"]].append(r)
    allw = set(qw) | set(git)
    state = {w: "BOTH" if w in qw and w in git else "QUEUE_ONLY" if w in qw else "GIT_ONLY" for w in allw}
    cnt = collections.Counter(state.values())
    who = collections.Counter(r["who"].split(",")[0].split(" ")[0] for r in q)
    untimed = sum(1 for r in q if r["ts"] is None)
    lags = []
    for w in allw:
        if state[w] != "BOTH":
            continue
        qt = [r["ts"] for r in qw[w] if r["ts"]]
        if qt:
            lags.append(((min(git[w]) - min(qt)).total_seconds() / 3600, w))
    lags.sort()
    print(json.dumps({"queue_lines_with_WO": len(q), "untimed_mentions": untimed,
                      "wo_states": dict(cnt), "writers": dict(who)}, indent=1))
    print("QUEUE_ONLY:", sorted(w for w in allw if state[w] == "QUEUE_ONLY"))
    print("GIT_ONLY (first 40):", sorted(w for w in allw if state[w] == "GIT_ONLY")[:40])
    if lags:
        import statistics
        v = [x for x, _ in lags]
        print(f"first-file minus first-timed-mention, hours: n={len(v)} min={v[0]:.2f} ({lags[0][1]}) "
              f"median={statistics.median(v):.2f} max={v[-1]:.2f} ({lags[-1][1]}); "
              f"negative = file before the log line: {sum(1 for x in v if x < 0)}")

if __name__ == "__main__":
    main(*sys.argv[1:3])

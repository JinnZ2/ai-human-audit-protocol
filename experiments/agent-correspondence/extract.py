"""written by: Claude (claude-opus-5-5, configured) · agent-correspondence experiment, step 1 · 2026-12-08 · co-authored, CC0
Read a repo's git history and turn the dispatch traffic into an event log, then measure it.
Stdlib only. Reads git; writes nothing into the repo.
usage: python3 -I extract.py <repo_dir> <out.jsonl>
Event = one file added under dispatch/orders/ or dispatch/returns/ (or dispatch/seals/), with:
  ts (commit time, ISO), commit, kind (order|return|seal|index), path, wo (all WO ids in the name),
  agent (from the return filename's 2nd field), fmt (extension), trailers (Agent/Model/Operator lines)
Rules: a WO id is matched as WO-[A-Za-z0-9]+ (sub-parts like -H1 kept separate where the name
carries them); the first commit that ADDS a path is its event; renames count as adds (stated)."""
import json, os, re, subprocess, sys, collections
from datetime import datetime

WO = re.compile(r"WO-[A-Za-z0-9]+(?:-[A-Z]{1,3}[0-9]{0,2})?")
TR = re.compile(r"^(Agent|Model|Operator|Runner):\s*(.+)$", re.M)

def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout

def events(repo):
    log = git(repo, "log", "origin/main", "--reverse", "--diff-filter=AR", "--name-status",
              "--format=@@%H%x09%cI%x09%an%x09%B%x00", "--", "dispatch")
    out, seen = [], set()
    for block in log.split("@@")[1:]:
        head, _, files = block.partition("\x00")
        h, ts, an, body = (head.split("\t", 3) + [""])[:4]
        tr = dict(TR.findall(body))
        for line in files.strip().splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            p = parts[-1]
            if p in seen:
                continue
            seen.add(p)
            sub = p.split("/")
            if len(sub) < 3:
                continue
            kind = {"orders": "order", "returns": "return", "seals": "seal"}.get(sub[1])
            if not kind:
                continue
            name = sub[-1]
            if "INDEX" in name or name.startswith("SHA256SUMS") or name == "RESULTS.md":
                kind = "index"
            agent, agent_from = None, None
            if kind == "return":
                f = name.split("_")
                agent = f[1].lower() if len(f) > 2 and re.match(r"\d{4}-\d{2}-\d{2}", f[0]) else None
                agent_from = "filename-field-2" if agent else None
                if agent is None:
                    m = re.search(r"(?:^|[_/-])(GPT|SarvamIndus|indus|kimi|grok|aisha)(?=[_.\-/]|$)",
                                  "/".join(sub[2:]), re.I)
                    agent = m.group(1).lower() if m else None
                    agent_from = "path-token" if agent else "UNKNOWN"
            out.append({"ts": ts, "commit": h[:12], "author": an, "kind": kind, "path": p,
                        "wo": sorted(set(WO.findall(name) + (WO.findall(sub[2]) if len(sub) > 3 else []))),
                        "agent": agent, "agent_from": agent_from, "fmt": os.path.splitext(name)[1].lstrip(".") or "dir",
                        "trailers": tr})
    return out

FAMILY = {"gpt": "openai", "indus": "sarvam", "sarvamindus": "sarvam", "kimi": "moonshot",
          "kimi-okcomputer": "moonshot", "grok": "xai", "aisha": "aisha", "muse": "muse", "bus": "relay"}

def measure(ev):
    t = lambda e: datetime.fromisoformat(e["ts"])
    orders = {}
    for e in ev:
        if e["kind"] == "order":
            for w in e["wo"]:
                orders.setdefault(w, e)
    rets = collections.defaultdict(list)
    for e in ev:
        if e["kind"] == "return":
            for w in e["wo"]:
                rets[w].append(e)
    rows = []
    for w, o in sorted(orders.items(), key=lambda kv: kv[1]["ts"]):
        rs = rets.get(w, [])
        lat = [(t(r) - t(o)).total_seconds() / 3600 for r in rs]
        fams = sorted({FAMILY.get((r["agent"] or "?"), r["agent"] or "?") for r in rs})
        rows.append({"wo": w, "issued": o["ts"], "returns": len(rs), "families": fams,
                     "first_h": round(min(lat), 2) if lat else None,
                     "last_h": round(max(lat), 2) if lat else None,
                     "neg_latency": sum(1 for x in lat if x < 0)})
    orphan = sorted(w for w in rets if w not in orders)
    fmt = collections.Counter(e["fmt"] for e in ev if e["kind"] == "return")
    agents = collections.Counter(e["agent"] for e in ev if e["kind"] == "return")
    pairs = {(w, e["agent"]) for e in ev if e["kind"] == "return" for w in e["wo"]}
    naming = collections.Counter(e["agent_from"] for e in ev if e["kind"] == "return")
    no_wo = [e["path"] for e in ev if e["kind"] == "return" and not e["wo"]]
    with_tr = sum(1 for e in ev if e["trailers"])
    return {"orders": len(orders), "orders_with_return": sum(1 for r in rows if r["returns"]),
            "return_files": sum(1 for e in ev if e["kind"] == "return"),
            "returns_as_wo_agent_pairs": len(pairs), "agent_read_from": dict(naming),
            "returns_without_wo_in_name": len(no_wo), "returns_wo_without_order_file": len(orphan),
            "orphan_wo_sample": orphan[:15], "formats": dict(fmt), "agents": dict(agents),
            "events_with_commit_trailers": with_tr, "events": len(ev), "per_order": rows}

def events_any(repo):
    """Generic mode for repos without a dispatch/ folder: every file ADDED on ANY branch whose path holds a
    WO id or WORK_ORDER. kind: order (WORK_ORDER* or under orders/), return (path holds 'return'),
    wo-file (anything else carrying a WO id). Same field set as events(); agent from path tokens only."""
    log = git(repo, "log", "--all", "--reverse", "--diff-filter=AR", "--name-status",
              "--format=@@%H%x09%cI%x09%an%x09%B%x00")
    out, seen = [], set()
    for block in log.split("@@")[1:]:
        head, _, files = block.partition("\x00")
        h, ts, an, body = (head.split("\t", 3) + [""])[:4]
        tr = dict(TR.findall(body))
        for line in files.strip().splitlines():
            p = line.split("\t")[-1]
            low = p.lower()
            if p in seen or not (WO.search(p) or "work_order" in low):
                continue
            seen.add(p)
            name = p.split("/")[-1]
            kind = ("order" if "work_order" in name.lower() or "/orders/" in low
                    else "return" if "return" in low else "wo-file")
            m = re.search(r"(?:^|[_/-])(GPT|SarvamIndus|indus|kimi|grok|aisha|perplexity|muse|claude)(?=[_.\-/]|$)", p, re.I)
            out.append({"ts": ts, "commit": h[:12], "author": an, "kind": kind, "path": p,
                        "wo": sorted(set(WO.findall(p))), "agent": m.group(1).lower() if m else None,
                        "agent_from": "path-token" if m else "UNKNOWN",
                        "fmt": os.path.splitext(name)[1].lstrip(".") or "dir", "trailers": tr})
    return out

if __name__ == "__main__":
    repo, outp = sys.argv[1], sys.argv[2]
    ev = events_any(repo) if "--any" in sys.argv else events(repo)
    with open(outp, "w") as f:
        for e in ev:
            f.write(json.dumps(e) + "\n")
    m = measure(ev)
    print(json.dumps({k: v for k, v in m.items() if k != "per_order"}, indent=1))
    print("per order (wo, returns, families, first_h, last_h, neg):")
    for r in m["per_order"]:
        print(f"  {r['wo']:14} {r['returns']:3} {','.join(r['families']):40} {r['first_h']!s:>8} {r['last_h']!s:>8} {r['neg_latency']}")

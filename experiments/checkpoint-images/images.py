"""Checkpoint images: frozen, hash-anchored points that later work starts from.

An IMAGE is a JSON record that freezes one result: the claim, its scope, the
exact bytes it rests on (repo + full commit + path + sha256 of the blob),
any value that can be recomputed from those bytes, and the digests of the
images it was built from (parents). Its own id is the sha256 of its
canonical body, so it cannot be changed without becoming a different image.

Work that moves on from an image only has to deal with the image. If two
images later disagree, `conflict` walks both ancestries and verifies each
image from the oldest forward; the first one that no longer verifies is
where the replay starts. Images before it stand and are not redone.

Rules, enforced in code:
  - an image with open items is refused (`OpenItems`): a place still being
    measured is not a benchmark. The candidate stays a candidate file.
  - every source must resolve to bytes at make time; a source that cannot
    be read is refused, never recorded as "probably fine".
  - every recompute check must PASS at make time.
  - parents must exist and verify at make time.
  - verify returns PASS / FAIL / NOT_EVALUABLE per item. A repo that is not
    on this machine is NOT_EVALUABLE, never PASS.

Stdlib only. CC0. Usage:
  python3 images.py make SPEC.json --repo NAME=PATH ... [--dir images]
  python3 images.py verify DIGEST --repo NAME=PATH ... [--dir images]
  python3 images.py trace DIGEST [--dir images]
  python3 images.py conflict DIGEST_A DIGEST_B --repo NAME=PATH ... [--dir images]
  python3 images.py list [--dir images]
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PASS, FAIL, NOT_EVALUABLE = "PASS", "FAIL", "NOT_EVALUABLE"
FORMAT = "checkpoint-image/1"
HERE = Path(__file__).resolve().parent
DEFAULT_DIR = HERE / "images"
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
REQUIRED = ("title", "claim", "scope", "evidence", "sources", "made_by", "made_on")


class ImageError(Exception):
    pass


class OpenItems(ImageError):
    pass


# ---------------------------------------------------------------- canonical form

def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest_of(body: dict) -> str:
    return hashlib.sha256(canonical(body)).hexdigest()


# ---------------------------------------------------------------- sources

def read_blob(repo_path: str | None, commit: str, path: str):
    """Return (state, bytes_or_reason). Never raises for a missing repo."""
    if not repo_path or not Path(repo_path, ".git").exists():
        return NOT_EVALUABLE, "repo not on this machine"
    r = subprocess.run(["git", "-C", repo_path, "cat-file", "-e", commit + "^{commit}"],
                       capture_output=True)
    if r.returncode != 0:
        return NOT_EVALUABLE, "commit %s not in local clone (fetch it)" % commit[:12]
    r = subprocess.run(["git", "-C", repo_path, "show", "%s:%s" % (commit, path)],
                       capture_output=True)
    if r.returncode != 0:
        return FAIL, "path not present at that commit"
    return PASS, r.stdout


# ---------------------------------------------------------------- recompute checks

def _ssh_fingerprint(inp: str) -> str:
    """SHA256 fingerprint of an OpenSSH public key blob (the base64 field)."""
    raw = base64.b64decode(inp)
    return "SHA256:" + base64.b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")


def _sha256_text(inp: str) -> str:
    return hashlib.sha256(inp.encode("utf-8")).hexdigest()


RECOMPUTE = {"ssh_fingerprint": _ssh_fingerprint, "sha256_text": _sha256_text}


def run_recompute(item: dict) -> tuple[str, str]:
    fn = RECOMPUTE.get(item.get("check"))
    if fn is None:
        return NOT_EVALUABLE, "unknown check %r" % item.get("check")
    try:
        got = fn(item["input"])
    except Exception as e:  # malformed input is a FAIL, not a crash
        return FAIL, "error: %s" % e
    return (PASS if got == item["expect"] else FAIL), got


# ---------------------------------------------------------------- store

def image_path(dir_: Path, digest: str) -> Path:
    return Path(dir_) / ("%s.json" % digest[:16])


def load(dir_: Path, digest: str) -> dict:
    """Accept a full digest or a unique prefix."""
    dir_ = Path(dir_)
    hits = [p for p in dir_.glob("*.json") if p.stem.startswith(digest[:16])]
    for p in hits:
        rec = json.loads(p.read_text(encoding="utf-8"))
        if rec["digest"].startswith(digest):
            return rec
    raise ImageError("image %s not found in %s" % (digest[:16], dir_))


def all_images(dir_: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(dir_).glob("*.json"))]


# ---------------------------------------------------------------- make

def make(spec: dict, repos: dict, dir_: Path = DEFAULT_DIR) -> dict:
    missing = [k for k in REQUIRED if k not in spec or spec[k] in ("", None)]
    if missing:
        raise ImageError("spec missing fields: %s" % ", ".join(missing))
    if spec.get("open_items"):
        raise OpenItems("refused: %d open item(s): %s" % (
            len(spec["open_items"]), "; ".join(spec["open_items"])))
    if not spec["sources"] and not spec.get("recompute"):
        raise ImageError("an image needs at least one source or recompute check")

    sources = []
    for s in spec["sources"]:
        if not FULL_SHA.match(s.get("commit", "")):
            raise ImageError("source %s needs a full 40-character commit" % s.get("path"))
        state, data = read_blob(repos.get(s["repo"]), s["commit"], s["path"])
        if state != PASS:
            raise ImageError("source %s:%s unreadable: %s" % (s["repo"], s["path"], data))
        sources.append({"repo": s["repo"], "commit": s["commit"], "path": s["path"],
                        "sha256": hashlib.sha256(data).hexdigest()})

    for item in spec.get("recompute", []):
        state, got = run_recompute(item)
        if state != PASS:
            raise ImageError("recompute %s %s: got %s" % (item.get("check"), state, got))

    parents = []
    for p in spec.get("parents", []):
        rec = load(dir_, p)
        rep = verify(rec["digest"], repos, dir_)
        if rep["state"] == FAIL:
            raise ImageError("parent %s does not verify" % rec["digest"][:16])
        parents.append(rec["digest"])

    body = {"format": FORMAT,
            "title": spec["title"], "claim": spec["claim"], "scope": spec["scope"],
            "evidence": list(spec["evidence"]), "sources": sources,
            "recompute": list(spec.get("recompute", [])), "parents": parents,
            "not_covered": list(spec.get("not_covered", [])),
            "made_by": spec["made_by"], "made_on": spec["made_on"]}
    rec = {"digest": digest_of(body), "body": body}
    Path(dir_).mkdir(parents=True, exist_ok=True)
    out = image_path(dir_, rec["digest"])
    if out.exists():
        old = json.loads(out.read_text(encoding="utf-8"))
        if old["digest"] != rec["digest"]:
            raise ImageError("prefix collision at %s" % out.name)
    else:
        out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        out.with_suffix(".svg").write_text(picture(rec), encoding="utf-8")
    return rec


# ---------------------------------------------------------------- verify

def verify(digest: str, repos: dict, dir_: Path = DEFAULT_DIR, _seen=None) -> dict:
    _seen = set() if _seen is None else _seen
    rec = load(dir_, digest)
    body, items = rec["body"], []
    items.append(("digest", PASS if digest_of(body) == rec["digest"] else FAIL, "body hash"))
    for s in body["sources"]:
        state, data = read_blob(repos.get(s["repo"]), s["commit"], s["path"])
        if state == PASS:
            ok = hashlib.sha256(data).hexdigest() == s["sha256"]
            state, data = (PASS, "bytes match") if ok else (FAIL, "bytes differ")
        items.append(("source %s:%s" % (s["repo"], s["path"]), state, data))
    for r in body["recompute"]:
        state, got = run_recompute(r)
        items.append(("recompute %s" % r["check"], state, got))
    for p in body["parents"]:
        if p in _seen:
            items.append(("parent %s" % p[:16], FAIL, "cycle"))
            continue
        _seen.add(p)
        try:
            sub = verify(p, repos, dir_, _seen)
            items.append(("parent %s" % p[:16], sub["state"], sub["title"]))
        except ImageError as e:
            items.append(("parent %s" % p[:16], FAIL, str(e)))
    states = {s for _, s, _ in items}
    overall = FAIL if FAIL in states else (NOT_EVALUABLE if NOT_EVALUABLE in states else PASS)
    return {"digest": rec["digest"], "title": body["title"], "state": overall,
            "items": [{"item": i, "state": s, "detail": d if isinstance(d, str) else ""}
                      for i, s, d in items]}


# ---------------------------------------------------------------- trace / conflict

def ancestry(digest: str, dir_: Path = DEFAULT_DIR) -> list[str]:
    """Oldest first, each image once, the given image last."""
    order, seen = [], set()

    def walk(d):
        rec = load(dir_, d)
        if rec["digest"] in seen:
            return
        seen.add(rec["digest"])
        for p in rec["body"]["parents"]:
            walk(p)
        order.append(rec["digest"])

    walk(digest)
    return order


def conflict(a: str, b: str, repos: dict, dir_: Path = DEFAULT_DIR) -> dict:
    """Two images disagree. Shared ancestors stand unless they fail. On each
    side, the first image (oldest first) that does not verify is where the
    replay starts; everything before it is kept as is."""
    A, B = ancestry(a, dir_), ancestry(b, dir_)
    shared = [d for d in A if d in B]
    out = {"shared": shared}
    for name, chain in (("a", A), ("b", B)):
        replay_from, rows = None, []
        for d in chain:
            rep = verify(d, repos, dir_)
            # verify() already folds parent states in; judge this image alone
            own = [i for i in rep["items"] if not i["item"].startswith("parent ")]
            st = FAIL if any(i["state"] == FAIL for i in own) else (
                NOT_EVALUABLE if any(i["state"] == NOT_EVALUABLE for i in own) else PASS)
            rows.append((d, st))
            if st == FAIL and replay_from is None:
                replay_from = d
        out[name] = {"chain": rows, "replay_from": replay_from,
                     "kept": [d for d, _ in rows[: [r[0] for r in rows].index(replay_from)]]
                     if replay_from else [d for d, _ in rows]}
    return out


# ---------------------------------------------------------------- picture

def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _wrap(s: str, n: int = 74) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + ([cur] if cur else [])


def picture(rec: dict) -> str:
    """A plain SVG card of the image. It is a view: the JSON is the anchor."""
    b = rec["body"]
    rows = [("t", b["title"]), ("m", "image " + rec["digest"])]
    rows += [("h", "CLAIM")] + [("p", l) for l in _wrap(b["claim"])]
    rows += [("h", "SCOPE")] + [("p", l) for l in _wrap(b["scope"])]
    rows += [("h", "RESTS ON")]
    for s in b["sources"]:
        rows.append(("m", "%s@%s:%s" % (s["repo"], s["commit"][:12], s["path"])))
        rows.append(("m", "  sha256 " + s["sha256"]))
    for r in b["recompute"]:
        rows.append(("m", "recompute %s -> %s" % (r["check"], r["expect"])))
    rows += [("h", "PARENTS")] + ([("m", p) for p in b["parents"]] or [("p", "none")])
    if b["not_covered"]:
        rows += [("h", "NOT COVERED")] + [("p", l) for x in b["not_covered"] for l in _wrap(x)]
    rows.append(("m", "%s . %s . CC0" % (b["made_by"], b["made_on"])))
    style = {"t": ("16", "bold", "sans-serif"), "h": ("11", "bold", "sans-serif"),
             "p": ("12", "normal", "sans-serif"), "m": ("10", "normal", "monospace")}
    y, parts = 28, []
    for kind, text in rows:
        size, weight, fam = style[kind]
        if kind == "h":
            y += 6
        parts.append('<text x="16" y="%d" font-size="%s" font-weight="%s" font-family="%s">%s</text>'
                     % (y, size, weight, fam, _esc(text)))
        y += int(size) + 6
    h = y + 10
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="%d" viewBox="0 0 640 %d">'
            '<rect width="640" height="%d" fill="#ffffff" stroke="#222" stroke-width="2"/>'
            '<g fill="#111">%s</g></svg>\n' % (h, h, h, "".join(parts)))


# ---------------------------------------------------------------- cli

def _repos(args: list[str]) -> dict:
    out = {}
    for a in args:
        k, _, v = a.partition("=")
        out[k] = os.path.expanduser(v)
    return out


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    repos, dir_, pos = [], DEFAULT_DIR, []
    i = 0
    while i < len(rest):
        if rest[i] == "--repo":
            repos.append(rest[i + 1]); i += 2
        elif rest[i] == "--dir":
            dir_ = Path(rest[i + 1]); i += 2
        else:
            pos.append(rest[i]); i += 1
    R = _repos(repos)
    try:
        if cmd == "make":
            rec = make(json.loads(Path(pos[0]).read_text(encoding="utf-8")), R, dir_)
            print("MADE", rec["digest"], rec["body"]["title"])
        elif cmd == "verify":
            rep = verify(pos[0], R, dir_)
            print(rep["state"], rep["digest"][:16], rep["title"])
            for it in rep["items"]:
                print("  %-14s %s %s" % (it["state"], it["item"], it["detail"]))
            return 0 if rep["state"] != FAIL else 1
        elif cmd == "trace":
            for d in ancestry(pos[0], dir_):
                print(d[:16], load(dir_, d)["body"]["title"])
        elif cmd == "conflict":
            res = conflict(pos[0], pos[1], R, dir_)
            print("shared ancestors:", [d[:16] for d in res["shared"]])
            for side in ("a", "b"):
                s = res[side]
                print("side", side, "replay from:", (s["replay_from"] or "none")[:16],
                      "kept:", [d[:16] for d in s["kept"]])
        elif cmd == "list":
            for rec in all_images(dir_):
                print(rec["digest"][:16], rec["body"]["made_on"], rec["body"]["title"])
        else:
            print("unknown command", cmd)
            return 2
    except OpenItems as e:
        print("REFUSED", e)
        return 3
    except ImageError as e:
        print("ERROR", e)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

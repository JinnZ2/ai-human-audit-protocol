# Checkpoint images (experiment in progress)

**Question:** can a result be frozen as a fixed point (an *image*) so that later work starts from
it instead of redoing everything behind it? And when two images disagree, can the fault be traced
back so that only the calculations after the last good image are replayed?

This is the owner's idea, spoken 2026-12-08: "anything that is moving from that only has to deal
with that image. If that image ends up having inconsistency against other images, then they can
come back and do the calculations previous of that image to see where that one went wrong."
It works like a survey benchmark or a saved simulation state.

## What an image is

`images/<digest16>.json` holds `{"digest", "body"}`. The digest is the sha256 of the canonical body,
so changing any byte makes it a different image. The body holds:

- the claim, its scope, the evidence lines, and what it does **not** cover;
- **sources**: the repo, the full 40-character commit, the path, and the sha256 of the bytes at that commit;
- **recompute**: values anyone can recompute from scratch (for example an SSH fingerprint from the key line);
- **parents**: the digests of the images it was built from.

`images/<digest16>.svg` is the picture of the same record. It is a view. The JSON is the anchor.

## Rules, enforced in `images.py`

- An image with open items is refused. A place still being measured is not a benchmark. It stays in
  `candidates/` until the open items are closed.
- A source that cannot be read is refused. A short commit id is refused.
- Every recompute check and every parent must pass at make time.
- `verify` gives PASS / FAIL / NOT_EVALUABLE for each item. A repo that is not on the machine reads
  NOT_EVALUABLE, never PASS.
- `conflict A B` walks both ancestries from oldest to newest. The first image on each side that no
  longer verifies is where the replay starts. Shared ancestors and everything before that point are kept.

## Seeded (2026-12-08)

| digest | image | verify here |
|---|---|---|
| e662f1d2643caeb4 | python -I keeps the script folder off sys.path on 3.9 and 3.10 (WO-SEC-PY) | PASS against JinnZ2 f462d37 |
| 6a6cd1f613a30b54 | GitHub Ed25519 host key -> SHA256 fingerprint (recomputed) | PASS; the recompute passes with no clone |
| 78924c4ea378fea4 | Thompson Hill: engine out on the descent into Duluth, stop assembled (added 2026-12-08) | PASS against Simulators 800498b and JinnZ2 f514de4 |

**Correction (2026-12-08):** Thompson Hill was first refused as a candidate on two "open" items: exit 37 OPEN
(WO-X30 C) and place identification OPEN (WO-X29 B). Both had already been settled by the owner. Exit 37 in the
record was the 37th Street exit on the Duluth descent, after the label lost its street, and I-94 exit 37 at Rothsay
is a separate event (Simulators grade-stop.json corrections, 2026-12-08 07:45-07:51). The refusal read stale
lines in the WO-X29/X30 results. Those lines and the JinnZ2 case file were synced (JinnZ2 #343), and the case is
now an image. Lesson for `make`: an open item must be checked against the newest record, not the first one found.

## Serving images to agents (MCP)

`mcp_server.py` is a stdlib Model Context Protocol server over stdio (newline-delimited JSON-RPC). It
answers `initialize`, `resources/list` and `resources/read` (uri `image://<digest>`). It serves the frozen
record and does not vouch for it: an agent that needs trust runs `images.py verify` against its own clones.

```
python3 -I experiments/checkpoint-images/images.py list
python3 -I experiments/checkpoint-images/images.py verify e662f1d2 --repo JinnZ2=~/JinnZ2
python3 -I experiments/checkpoint-images/images.py make SPEC.json --repo JinnZ2=~/JinnZ2
python3 -I experiments/checkpoint-images/images.py conflict A B --repo NAME=PATH
python3 -I experiments/checkpoint-images/mcp_server.py
```

## Not checked

- No real MCP client has connected yet; the server is tested only by feeding it JSON-RPC lines.
- No two real images have disagreed yet, so `conflict` has run only on a constructed fixture
  (`tests/test_checkpoint_images.py`).
- An image proves the bytes and the recomputation, not that the reasoning in the claim is right.
  That still needs the independent returns it was built from.

Tests: `python -m pytest tests/test_checkpoint_images.py` (10). CC0.

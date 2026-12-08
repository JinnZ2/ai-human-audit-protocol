"""Serve checkpoint images as fixed MCP resources over stdio.

Minimal Model Context Protocol server, stdlib only: newline-delimited
JSON-RPC 2.0 on stdin/stdout. It answers `initialize`, `resources/list`,
`resources/read`, and `ping`. Any agent that speaks MCP can list the
images and pull one by uri `image://<digest>`; what it reads is the frozen
JSON, so it starts from the anchor instead of redoing the work behind it.

It serves, it does not verify: an agent that needs to trust an image runs
`images.py verify` against its own clones. Read-only; no tools exposed.

Run:  python3 mcp_server.py [--dir images]
CC0.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # deliberate: sibling module; run with -I still finds it
import images  # noqa: E402

PROTOCOL = "2025-06-18"


def handle(msg: dict, dir_: Path):
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:  # notification
        return None
    if method == "initialize":
        result = {"protocolVersion": params.get("protocolVersion", PROTOCOL),
                  "capabilities": {"resources": {}},
                  "serverInfo": {"name": "checkpoint-images", "version": "1"}}
    elif method == "ping":
        result = {}
    elif method == "resources/list":
        result = {"resources": [
            {"uri": "image://" + r["digest"], "name": r["body"]["title"],
             "description": r["body"]["claim"][:200], "mimeType": "application/json"}
            for r in images.all_images(dir_)]}
    elif method == "resources/read":
        uri = params.get("uri", "")
        if not uri.startswith("image://"):
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32602, "message": "uri must be image://<digest>"}}
        try:
            rec = images.load(dir_, uri[len("image://"):])
        except images.ImageError as e:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32002, "message": str(e)}}
        result = {"contents": [{"uri": "image://" + rec["digest"], "mimeType": "application/json",
                                "text": json.dumps(rec, indent=2, ensure_ascii=False)}]}
    else:
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32601, "message": "method not found: %s" % method}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(stdin=sys.stdin, stdout=sys.stdout, dir_: Path = images.DEFAULT_DIR) -> None:
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            out = handle(msg, dir_)
        if out is not None:
            stdout.write(json.dumps(out) + "\n")
            stdout.flush()


if __name__ == "__main__":
    d = images.DEFAULT_DIR
    if "--dir" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--dir") + 1])
    serve(dir_=d)

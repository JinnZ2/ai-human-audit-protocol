"""Tests for experiments/checkpoint-images (images.py, mcp_server.py)."""
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

D = Path(__file__).resolve().parent.parent / "experiments" / "checkpoint-images"
sys.path.insert(0, str(D))
import images  # noqa: E402
import mcp_server  # noqa: E402


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "src"
    r.mkdir()
    git(r, "init", "-q")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    (r / "a.txt").write_text("alpha\n")
    (r / "b.txt").write_text("beta\n")
    git(r, "add", ".")
    git(r, "commit", "-qm", "one")
    return r, git(r, "rev-parse", "HEAD")


def spec(commit, path="a.txt", parents=(), title="t", **kw):
    s = {"title": title, "claim": "c", "scope": "s", "evidence": ["e"],
         "sources": [{"repo": "R", "commit": commit, "path": path}],
         "parents": list(parents), "made_by": "test", "made_on": "2026-12-08"}
    s.update(kw)
    return s


def test_make_verify_and_digest_stable(repo, tmp_path):
    r, c = repo
    rec = images.make(spec(c), {"R": str(r)}, tmp_path / "img")
    assert rec["digest"] == images.digest_of(rec["body"])
    assert images.verify(rec["digest"], {"R": str(r)}, tmp_path / "img")["state"] == "PASS"
    assert (tmp_path / "img" / (rec["digest"][:16] + ".svg")).exists()
    again = images.make(spec(c), {"R": str(r)}, tmp_path / "img")
    assert again["digest"] == rec["digest"]


def test_open_items_refused(repo, tmp_path):
    r, c = repo
    with pytest.raises(images.OpenItems):
        images.make(spec(c, open_items=["exit 37 OPEN"]), {"R": str(r)}, tmp_path / "img")
    assert not (tmp_path / "img").exists() or not list((tmp_path / "img").glob("*.json"))


def test_short_sha_and_unreadable_source_refused(repo, tmp_path):
    r, c = repo
    with pytest.raises(images.ImageError):
        images.make(spec(c[:12]), {"R": str(r)}, tmp_path / "img")
    with pytest.raises(images.ImageError):
        images.make(spec(c, path="nope.txt"), {"R": str(r)}, tmp_path / "img")
    with pytest.raises(images.ImageError):
        images.make(spec(c), {}, tmp_path / "img")


def test_missing_repo_is_not_evaluable_never_pass(repo, tmp_path):
    r, c = repo
    rec = images.make(spec(c), {"R": str(r)}, tmp_path / "img")
    assert images.verify(rec["digest"], {}, tmp_path / "img")["state"] == "NOT_EVALUABLE"


def test_edited_body_fails(repo, tmp_path):
    r, c = repo
    rec = images.make(spec(c), {"R": str(r)}, tmp_path / "img")
    p = tmp_path / "img" / (rec["digest"][:16] + ".json")
    j = json.loads(p.read_text())
    j["body"]["claim"] = "edited"
    p.write_text(json.dumps(j))
    assert images.verify(rec["digest"], {"R": str(r)}, tmp_path / "img")["state"] == "FAIL"


def test_recompute_pass_and_fail():
    good = {"check": "ssh_fingerprint",
            "input": "AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl",
            "expect": "SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU"}
    assert images.run_recompute(good)[0] == "PASS"
    assert images.run_recompute(dict(good, expect="SHA256:x"))[0] == "FAIL"
    assert images.run_recompute(dict(good, input="!!"))[0] == "FAIL"
    assert images.run_recompute({"check": "nope", "input": "", "expect": ""})[0] == "NOT_EVALUABLE"


def test_trace_and_conflict_replays_only_from_the_broken_image(repo, tmp_path):
    r, c = repo
    R, d = {"R": str(r)}, tmp_path / "img"
    base = images.make(spec(c, title="base"), R, d)
    mid = images.make(spec(c, path="b.txt", parents=[base["digest"]], title="mid"), R, d)
    left = images.make(spec(c, parents=[mid["digest"]], title="left"), R, d)
    right = images.make(spec(c, path="b.txt", parents=[mid["digest"]], title="right"), R, d)
    assert images.ancestry(left["digest"], d) == [base["digest"], mid["digest"], left["digest"]]
    # break "right" by editing its recorded source hash
    p = d / (right["digest"][:16] + ".json")
    j = json.loads(p.read_text())
    j["body"]["sources"][0]["sha256"] = "0" * 64
    j["digest"] = images.digest_of(j["body"])  # tamper consistently: digest check alone passes
    p.unlink()
    (d / (j["digest"][:16] + ".json")).write_text(json.dumps(j))
    res = images.conflict(left["digest"], j["digest"], R, d)
    assert res["shared"] == [base["digest"], mid["digest"]]
    assert res["a"]["replay_from"] is None
    assert res["b"]["replay_from"] == j["digest"]
    assert res["b"]["kept"] == [base["digest"], mid["digest"]]


def test_mcp_list_and_read(repo, tmp_path):
    r, c = repo
    d = tmp_path / "img"
    rec = images.make(spec(c, title="served"), {"R": str(r)}, d)
    reqs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read",
             "params": {"uri": "image://" + rec["digest"]}},
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "image://ffff"}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call"}]
    out = io.StringIO()
    mcp_server.serve(io.StringIO("\n".join(json.dumps(q) for q in reqs) + "\nnot json\n"), out, d)
    resp = [json.loads(l) for l in out.getvalue().splitlines()]
    assert [x.get("id") for x in resp] == [1, 2, 3, 4, 5, None]
    assert resp[1]["result"]["resources"][0]["name"] == "served"
    body = json.loads(resp[2]["result"]["contents"][0]["text"])
    assert body["digest"] == rec["digest"]
    assert "error" in resp[3] and "error" in resp[4] and resp[5]["error"]["code"] == -32700


def test_seeded_images_are_self_consistent():
    recs = images.all_images(images.DEFAULT_DIR)
    assert len(recs) >= 3
    for rec in recs:
        rep = images.verify(rec["digest"], {}, images.DEFAULT_DIR)
        assert rep["state"] in ("PASS", "NOT_EVALUABLE")  # repo absent in CI: never FAIL
        assert rep["items"][0]["state"] == "PASS"


def test_open_items_refusal_is_by_rule_not_by_file():
    # The Thompson Hill candidate was refused on two "open" items that the owner had
    # already settled (exit 37 = 37th Street, label drift; Rothsay a separate event).
    # It is now an image. The refusal rule itself stays: open items refuse.
    s = {"title": "t", "claim": "c", "scope": "s", "evidence": ["e"], "sources": [],
         "recompute": [], "made_by": "x", "made_on": "2026-12-08", "open_items": ["unsettled"]}
    with pytest.raises(images.OpenItems):
        images.make(s, {}, Path("/nonexistent"))

written by: Claude (claude-opus-5-5, configured) · agent-correspondence experiment · 2026-12-08 · co-authored, CC0

# Agent correspondence across repos (experiment in progress)

Status: OPEN. Step 1 (measure what already happened) done. Step 2 (each family designs a protocol from
the same data) out as WO-CORR. Claude's own design is SEALED (JinnZ2 dispatch/seals/2026-12-08_WO-CORR.json).

## Question
How do independent AI agents from different vendors, who never talk to each other directly,
coordinate work across many repos with a human relay on a phone? What protocol would make that
coordination traceable, loss-detecting and still independent (no convergence)?

## Reference point
Google Antigravity (agent-first development platform): an agent manager over many agents, and agents
report through artifacts (task lists, plans, walkthroughs) a human can check and comment on.
[C] https://developers.googleblog.com/en/build-with-google-antigravity-our-new-agentic-development-platform/
(read depth: SNIPPET, search results only). Difference from here: one platform and runtime there;
here several vendors with no shared runtime, and the repo itself is the medium.

## Data (already produced, five days of real traffic)
- `extract.py` reads a repo's git history and turns every file added under dispatch/orders,
  dispatch/returns, dispatch/seals into an event (time, commit, kind, WO ids, agent, format, trailers).
  `python3 -I extract.py <JinnZ2 checkout, full history> <out.jsonl>`
- Snapshot: JinnZ2 main 2a0f1eba03e68ecfa9994465cce60a260125ebf5 ->
  `events_JinnZ2_2a0f1eba03e6.jsonl`, `MEASURES_JinnZ2_2a0f1eba03e6.txt`
- Rules stated in extract.py. A "return" counted two ways: files (206) and (WO, agent) pairs (185).

## First measures [R] (from the snapshot)
- 37 order files; 31 got at least one return
- 69 WO ids answered with NO order file (orders sent from chat or QUEUE before orders/ existed)
- agent identity: from filename field 2 = 78 files, from another path token = 123, UNKNOWN = 5;
  four naming schemes in five days
- formats: zip 100, md 41, txt 41, docx 18, other 6
- filing latency (order filed -> return filed) mostly under ~1.5 h. This times the relay and the
  filing, not the agents' work: no send or receive timestamp exists anywhere. That absence is a finding.

## Not checked
- Other repos' dispatch traffic (Mathematic-economics, Simulators model-relay, Nexus): JinnZ2 only so far
- message CONTENT (who read whom, which findings were applied): names and commits only
- QUEUE.md lines as events (a second source; not parsed yet)

## Next
WO-CORR returns -> open the seal -> compare designs (DISAGREEMENT_TRIAGE T1-T5) -> replay the five days
of traffic through each design and count what each would have caught -> keep testing on new traffic.

## 2026-12-08 13:05 additions (steps 1b, 1c)
- `queue_vs_git.py` + `QUEUE_VS_GIT_JinnZ2_2a0f1eba03e6.txt` [R]: QUEUE.md (the human-readable log) against git.
  108 WO ids: 20 in both, 86 only in git (never logged), 2 only in QUEUE (filed after the snapshot).
  Where both exist, the file came BEFORE the log line in 18 of 20 (median -0.26 h): the log trails the work.
  All 74 dated QUEUE lines and all 69 QUEUE commits are Claude's; the file names Muse as keeper.
- `extract.py --any`: generic mode for repos without dispatch/ (any added path with a WO id or WORK_ORDER,
  all branches). Snapshots: Simulators (168 events, 104 WORK_ORDER files, Aug 23 - Dec 4: one-builder shape),
  Living-Intelligence-Database (22), Mathematic-economics (11). No return files found in those three by path.
- `HISTORY_FAILURES.md`: 13 failure classes already on record from past conversations, plus two earlier
  coordination builds (method-layer instrument-dispatch PR #50; the May polyglot dispatcher).

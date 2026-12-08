written by: Claude (claude-opus-5-5, configured) · agent-correspondence experiment, step 1c · 2026-12-08 · co-authored, CC0

# Coordination failures already on record (past conversations, Feb-Dec 2026)

Owner (voice, 2026-12-08): "basically we've been running an experiment whether we've known it or not."
Source: the owner's past Claude conversations, read through conversation search (SNIPPET depth: chat
summaries and fragments, not full transcripts). Each row is a mechanism, not a person. [C] = stated in the
source fragment; dates are the chat's last-updated date, so an event can be earlier.

```text
id    failure class                         what happened                                        source (chat, date)
H01   source misattributed                  Perplexity's output read as GPT's; code dismissed     2026-02 "Running out of GPT messages"
                                            before its math was checked
H02   self-reported model unreliable        one model named itself Claude, ChatGPT and Google     2026-12-03 "Humor framework and merged PRs"
                                            across runs; operator (app) kept as identity field
H03   hidden non-independence               two Perplexity instances on the same model as Claude; 2026-12-03 same
                                            Manus model unknown -> not counted as independent
H04   adjudication carries the frame        generated test cases surface-correct, keys internally 2026-09 "Initial greeting" (benchmark)
                                            contradictory; the key is what needs auditing, and
                                            internal-consistency checks are blind to it
H05   coordinator miscount                  Claude miscounted rows (11 vs 10) while relaying a     2026-11 "AI defenses against planted
                                            review; logged to the firing log                      subliminal learning"
H06   decision label without the decider    "Decision (operator...)" written without her choice;  2026-12-04 "PR triage before road trip"
                                            re-recorded as decided by evidence
H07   state vocabulary error                DECLINED written where BLOCKED was true                2026-12-04 same
H08   credit exhaustion reroutes work       Manus, Perplexity out of credits; posting moved        2026-12-04 same
H09   voice/text context split              voice mode produced text artifacts, not tool calls;   2026-05 "Knowledge decay and claim audit
                                            files did not persist; fixed by an artifact-marker     framework"
                                            protocol (VOICE_ARTIFACT / END_ARTIFACT)
H10   pointer with no target                "a pointer with no target": references a cold reader  JinnZ2 dispatch/WORK_ORDER_FORMAT.md
                                            cannot resolve                                         (Indus, 2026-12-06)
H11   addressee read as runner              order to Grok, run by Indus, nearly filed as Grok     same file (WO-GR4)
H12   "sent" that was not sent              coordinator said an order was in the chat; it was not 2026-12-08 this session
H13   named keeper never wrote              QUEUE.md says Muse keeps it; all 74 dated lines and    QUEUE_VS_GIT_JinnZ2_2a0f1eba03e6.txt [R]
                                            69 commits are Claude's
```

## Prior coordination builds already in the ecosystem (not yet compared)

```text
method-layer experimental/instrument-dispatch/ (PR #50, on HOLD, unmerged as of 2026-12-01):
  correspondence matrix, dispatcher over existing instruments (pinned by sha256, imported not copied),
  shared envelope with five absence states, assumption revalidation; reviews by Perplexity, Manus, Kimi
2026-05 polyglot dispatcher (dispatcher.py v1 symbolic router; v2 energy-well router; waste audit;
  13 language runners incl. COBOL) - where it lives now: NOT located in this pass
Simulators: 104 WORK_ORDER files Aug-Dec 2026 (events_Simulators_*.jsonl): one-builder shape
  (owner -> order file -> one build session), not the multi-family fan-out of JinnZ2 dispatch
```

## Not checked
- full transcripts (only summaries and fragments were read)
- chats before 2026-02 and any chat the search does not reach
- whether each failure recurred after its fix (needs per-class counts over time)

## Addendum 2026-12-08 13:20: back to January 2026 (owner voice: "all the way back")
Read: the 20 most recent chats before 2026-02-01 (titles + opening turns, SNIPPET). Most are not
multi-agent work; two coordination failures found:

```text
H14   handoff encoding blocked in transit   base64 used to pass compressed material between Claude     2026-01-12 "Frustration with base64
                                            instances was flagged by a filter and the chat paused;     encoding issue"
                                            the channel, not the content, stopped the handoff
H15   voice transcription corrupts IDs      "Claude" transcribed as "Todd" / "Tom"; identifiers         2026-01-28 "Clarifying identity
                                            (names, numbers) are what voice relay damages first        with Claude"
```
Earliest multi-agent coordination found so far: February 2026 (H01). Chats before 2026-01-12 not reached.

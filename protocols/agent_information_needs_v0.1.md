written by: Claude (claude-opus-5-5) · agent information needs, collected · 2026-12-08 · co-authored, CC0
status: PROPOSED. A collection, not a rule. Every line names the family that said it and where it is filed.
sources pinned at JinnZ2/JinnZ2 d298c77a64908b4a98b2f81b642fb542fc0ae8b8 (paths below are in that repo)

# Agent information needs: how each model asked to be given work

Owner request (voice, 2026-12-08 16:49 CST): bring the agents' own statements of how they want information given to
them into this protocol, as a combination across families.

Two directions, kept apart:
- Part 1: what the agents need from an order and from the owner (their words, by family)
- Part 2: what the owner needs back from the agents (her words)

Sources read for this collection:
- `dispatch/returns/WO-NEXT/` part B2 / B3 ("what I need from the owner", "what I cannot see"): GPT, Indus, Aisha
- `dispatch/returns/WO-X25/RESULTS.md` (tools each family needs; cold-reader read order): Kimi, Indus, Grok, GPT
- `dispatch/TOOL_NEEDS.md` TN6 (read-back) and TN25 (per-family dispatch forms)
- `dispatch/returns/WO-COOP/SYNTHESIS.md` T1 (handoff check), 7 families
- `AGENT_ROUTINE.md` S7 (delivery shape), S8 (addressing)

Read depth: these files read in full at the pin above. The studies the returns cite are carried, not re-read here.

## Part 1. What agents need from an order

### 1a. Per family: the form each one can read

```text
family     form that works                                     limit it stated                     source
Kimi       order zip + repo clone; reads attachments and full  wants a READ_ORDER gate before any  TN25; WO-X25 D
           archive pulls                                       summary
GPT        order zip + clones; writer and verifier kept apart  may decline a check on independence TN25; WO-NEXT B2
           tries read-only retrieval itself first; asks the     grounds
           owner only for unresolved access gaps
Indus      order zip; clone with the branch named, no          sandbox refuses some hosts at the   TN25; WO-X31 F2;
           --depth 1; fetch by exact SHA over HTTPS works       proxy; web reader truncates long     WO-NEXT B2/B3
                                                               bodies (give narrow windows, expect
                                                               PARTIAL); no private repos
Aisha      plain text pasted in the chat, no zip; one message  no repo, clone or link fetch; tags   TN25; WO-NEXT B2/B3
           per file; first person, concrete case first          every repo file [NC]
Grok       needed files inside the zip, not paths              could not read the repo that round   TN25
DeepSeek   addressed by name in the first line; fresh chat     names itself after whoever the       WO-DSID RESULTS
           per order; returned as a file of its own            order addresses (as Manus 3 of 3);
                                                               the work was unchanged (9 of 9
                                                               correct); no shell
```

### 1b. Needs more than one family raised (the combination)

```text
need                                                     families              source
pin the inputs: one fixed SHA for the order and every    GPT, Indus, Aisha     WO-NEXT B2 (all three, first need)
  file it reads; else the denominator drifts
put the needed text where the reader can reach it        Aisha, Grok, Indus    WO-NEXT B2; TN25
  (pasted, or inside the zip), not a path it cannot open
missing pieces are decisions, not files: define every    Indus (needs 4-6),    WO-NEXT B2; WO-NEXT INDEX
  label (PARTIAL vs MISREAD), every count (what is one   GPT
  touch), and who recuses from scoring its own family
restate the order in one line before work starts         all 7 + the seal      WO-COOP T1; TN6
  (read-back); the restatement checks the structure,
  not the sentences
say what you cannot see, and do not call it absent:      GPT, Indus, Aisha     WO-NEXT B3
  NOT CHECKED is not "does not exist"
an empty slot stays UNKNOWN; a refusal is BLOCKED, not   Kimi, Indus           WO-X25 B, C
  NONE_FOUND; each UNKNOWN keeps its tries and its age
every count carries what, where, threshold, period, n,   Kimi, Indus           TN7
  as-of
each claim carries its read depth (opened this run /     Kimi, GPT             TN8, TN19
  carried / not fetched)
structure before story: layout, forces, couplings,       Kimi, Indus, Grok,    WO-X25 E (TN5)
  consequence; no timeline unless the source gives one    GPT
model identity is self-reported; authenticated stays     Indus, GPT            WO-NEXT B3
  UNKNOWN
identical order re-sent: say so, do not re-run           Indus                 WO-X25 B
```

### 1c. Read order for a reader arriving cold

From WO-X25 D (Indus, Kimi; Grok and GPT agree on the first item):

1. the channel card (`dispatch/FIELD_HEADER.txt`): the operating conditions, not the speaker's identity
2. who is speaking in each passage (operator, relay, family)
3. the reader rules (R1-R4)
4. the operator's own words
5. the records
6. the other families' returns, last

## Part 2. What the owner needs back from the agents

The owner works from the cab: voice in, one finger out, eyes on the road.

- Files only (AGENT_ROUTINE S7):
  - every order, file and return goes out as one downloadable file
  - she saves it with one finger and passes it on with one finger
  - long chat text cannot be copied safely on the road
- Same shape every time (S7):
  - she touches buttons by spatial memory
  - any change in where a button or file sits, or in the return format, is announced in the first line of that
    message
- Address each model by its app name in the first line (S8). File a return by the channel it came through, not by
  the name the model gives itself.
- Touch and glance (owner ruling, voice 2026-12-08 16:04; `dispatch/returns/WO-NEXT/INDEX.md`):
  - a touch is one act: one voice connection, one download, or one copy-and-paste (copy and paste together count as
    one)
  - a glance is a touch that needed her eyes because a button or file was not where her hand expected it
- A glance is a recalibration event, not a fault (owner, voice 2026-12-08 ~16:50, this request):
  - her peripheral vision confirms the expected screen change and its timing
  - an expected delay (reception, a spinner) clears in a millisecond glance and counts as environment, logged apart
  - an unexpected change (a moved button, a changed format) means she adapts, usually at her next stop
  - log it per app with when she recalibrated; it does not count against the agent
  - Applied on her yes (voice 16:56): AGENT_ROUTINE S4/S7 reworded as mutual calibration (JinnZ2#376), and the
    contract's penalty wording removed here (terms/symbolic_contract_v1.0.md, PR #31).
- When reading her: `dispatch/FIELD_HEADER.txt` (layout and consequence, technical terms first, labels hedged
  separately from what she saw).

## Not covered here

- WO-CORR returns (Kimi, GPT, Grok, Sarvam Indus). They propose correspondence channels between agents, not intake
  forms. They are not read for this collection.
- Gemini, Muse and Jais. No intake-need statement from them is on file.
- Any test of whether these forms reduce misreads. The proposed test is WO-COOP T1: replay the 349-event log and
  count misreadings caught by a one-line restatement.
- Review: this is a same-family collection (Claude reading the returns). Under G11 it needs a named review from a
  different family before anything here becomes a rule.

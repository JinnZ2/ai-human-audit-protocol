written by: Claude (claude-opus-5-5, configured) · coordination-literature · 2026-12-08 · co-authored, CC0

# What studies find on agent communication and coordination (study-aperture records)

Status: four study-aperture records, VALID under `assess.py check --strict`, all INCOMPLETE by
design. Read depth is the weak point: every source was read through a fetch tool that returns a
model-written summary, not the paper's own words. The records say so in each source's `detail`.
The generated reports print "sections read in full", which overstates this; the `detail` line
beside it is the correct statement. No number here was recomputed. Nothing here is established
beyond "the paper says this, as summarised".

Asked by the operator 2026-12-08: "search for some studies using the study aperture and find what
they are finding in agent communication and coordination."

## Files
- `build.sh`: rebuilds every record and report. `SA=/path/to/study-aperture bash build.sh`.
  Pinned study-aperture ef06bd8eafa1255a5df12839f92297384704682b.
- `s1_kim2026_scaling_agent_systems.{json,report.md}`: arXiv 2512.08296
- `s2_zhang2025_overvaluing_debate.{json,report.md}`: arXiv 2502.08788 (ABSTRACT only)
- `s3_kim2025_correlated_errors.{json,report.md}`: arXiv 2506.07962, ICML 2025
- `s4_tieman2026_process_diversity.{json,report.md}`: arXiv 2609.03422
- Reports are generated. Edit build.sh and rerun; do not edit a report.

## What they find (as summarised; claim ids point into the records)

| | Finding | Grade in record | What narrows it |
|---|---|---|---|
| S1 C1 | Independent agents amplify errors ~17.2x; a central coordinator holds it to ~4.4x | PARTIALLY_SUPPORTED | all agents share one base model per run |
| S1 C2 | Central coordination +80.8% on decomposable tasks; every multi-agent design loses 39-70% on sequential planning | PARTIALLY_SUPPORTED | some benchmarks run on 20-item subsets |
| S1 C3 | Once one agent alone scores above ~45%, adding agents costs more than it gains | PARTIALLY_SUPPORTED | one capability measure |
| S2 C1 | Multi-agent debate often does not beat one model reasoning step by step, or voting over its own samples | UNTESTED | abstract only |
| S2 C2 | Mixing model families helps debate | UNTESTED | abstract only, no numbers seen |
| S3 C1 | When two models both answer wrong, they pick the same wrong answer ~60% of the time (chance ~33%) | PARTIALLY_SUPPORTED | multiple choice; uniform chance model |
| S3 C2 | Same developer, same architecture, bigger and more accurate models share more errors | PARTIALLY_SUPPORTED | |
| S4 C1 | Models whose output processes differ more fail together less (rho -0.216, all 10 benchmarks) | PARTIALLY_SUPPORTED | one compressor; weaker under others |
| S4 C2 | Different-sounding output does not help; different process does (11.4 vs 12.7 majority-vote errors per 100) | PARTIALLY_SUPPORTED | modest effect |

## Read against the hierarchy discussion (2026-12-08)

The operator's position: hierarchy is needed where trust is low and agendas are hidden;
transparency is the scientific method's core; secrecy is a declared cost forced by other actors'
opacity.

1. **The hierarchy that helps in S1 is a checking hierarchy, not a hiding one.** "Centralized" in S1
   means one agent reads and validates the others' outputs before they combine. That is a
   transparency function: errors stop where someone looks. Independent agents with no checkpoint let
   errors multiply. This fits the operator's position. It does not test it, because see point 3.
2. **Task shape decides before trust does.** Decomposable work gains from a coordinator. Sequential
   work, where each step needs the last one finished, loses under every multi-agent design. So
   "when is hierarchy needed" has a second axis besides trust: can the work be split.
3. **None of the four studies has a hidden agenda in it.** Every agent in S1 and S2 is cooperative
   and set up by the same experimenter. The condition the operator names (untrusted, hidden
   agendas) is not measured. This is a gap, not a finding.
4. **Counting vendors does not count independent checks.** S3: different vendors still share the
   same wrong answer far above chance, more so within one developer. S4: there is a measurable
   proxy (how differently the outputs are produced) that predicts less shared failure; surface
   variety does not. This lands on our own data: in the WO-STANDIN cross-run the Claude and Kimi
   lanes shared one defect (units reported NOT_EVALUABLE instead of FAIL). Two vendors, one blind
   spot. Open decision recorded in S3 as D1: should a second model family count as an independent
   check, or must the decorrelation be shown?

## What none of them measures (this repo's setting)
- A human relay carrying work between agents, on a phone.
- Agents from different vendors with no shared runtime, coordinating only through files in a repo,
  asynchronously, over days.
- Any adversarial or hidden-agenda agent.

The five days of real traffic in `../agent-correspondence/` are data on the first two.

## Relation to WO-COOP
WO-COOP's sealed Claude return (private register, sealed before these reads) was written from
memory. These records were read after the seal and do not change it. They are comparison
material for when the seal opens.

## Not done
- Card 03 independence across S1-S4 (author and affiliation lists not read; S1 records DECLINED).
- Cards 02, 04-08, 10 not run.
- No figure recomputed; no full text read word for word (arxiv.org PDFs not fetched directly).

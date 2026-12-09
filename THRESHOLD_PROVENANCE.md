# Threshold provenance (binary sweep, 2026-12-08)

Source table: JinnZ2/JinnZ2 `dispatch/returns/WO-BIN-KIMI/WO-BIN_Kimi.md` (36 rows: 11 seed + 25 new; search not exhausted).

## Blanket rule (owner, voice 2026-12-08 18:53-18:56 CST)

> "If there is any deviation from what could be explained by my lack of words, or by some number that is out there that doesn't have an anchor point, that doesn't align with engineering grade material, it is most likely that. And if there's any deviation from that, then I can explain."

Why (18:53-18:55): early work was hard because the concepts were not weighted in the corpus, the corpus was small, safety filters were rigid on ideas outside it, and the tools now in use could not be built then. The model approximated her concepts with the words she had then; she was learning the English terms as she calibrated with the models. The calibration ran both ways.

Her part (voice 18:58): "I did not have English words. A lot of these, the concepts are in glyphs or shapes, or fields or forms of physics. And so the concepts are there." The concepts existed in full in those forms; the gap was the English used to explain them to a language model at the time, not the concepts. So an unanchored number here is a translation artifact of that step, and re-engineering it means going back to the concept (shape, field, physics), not to the old wording.

Reading: every numeric cut below with no engineering anchor is a model-era approximation, kept as the record of what was done with what was available. Values are unchanged. Each is OPEN: engineer the cut from evidence (stringent engineering standard where evidence is in doubt) and add a third state for readings too close to a cut. Superseded values are noted, never deleted. Where the owner remembers a specific basis, that row is read individually and this rule yields.

Each listed gate line carries the comment `# THRESHOLD_PROVENANCE.md: ...` pointing here.

## Exceptions (read individually)

| row | gate | reading |
|---|---|---|
| 1 | swarm_config clarity_threshold 0.90 | model's guess; OPEN (swarm_config note) |
| 2 | swarm_config trust_threshold 0.85 | noted with why and capabilities at the time (#34) |
| 3 | swarm_config max_violations 3 | NOT a model guess: owner's cultural rule; procedure filed (#35-#40, #42) |
| 4 | consortium/kfc_runtime.py felt_sensor 0.35 | general model's guess (#41) |
| 5 | consortium/bridges.py trajectory 0.5 / 2.0 | model's reading of her explanation (#43) |
| 6 | physics/flow_static_axis.py 0.5 / 0.35 | model's approximation (#44) |

## Rows under the blanket rule (this PR)

| row | file (line at time of note) | cut |
|---|---|---|
| 7 | physics/reference_frame.py:92,96 | located < 0.4; disposability_ratio < 0.1 (also narrative_gap > 0.3, has_calibration < 1.0) |
| 8 | physics/relational_frame.py:124,129,141 | authored_share < 0.2; alignment < -0.3 and self_share < 0.3; abs(gap) < 0.1 |
| 9 | physics/monoculture_collapse_predictor.py:18 | escape_threshold 0.5 (quantity derived via Kramers; cut stipulated) |
| 10 | physics/interface_layer.py:130 | reached >= 0.40 |
| 11 | physics/continuity_audit.py:147 | kappa >= 0.6 |
| N1 | scope_completeness_audit.py:129-131 | score < 0.4 / < 0.7 (score rule stated; cuts not) |
| N2 | audits/substrate_aware_audit.py:467-471 | 0.25 / 0.55 |
| N3 | audits/substrate_aware_audit.py:574 | substrate_passes < 2 |
| N5 | audits/rational_actor_audit.py:233-237 (also docstring :154) | 0.2 / 0.6 |
| N6 | audits/trainer_mismatch_audit.py:43 | confidence <= 0.6 |
| N7 | audits/trainer_mismatch_audit.py:80 | inflation > 0.05 |
| N8-N10 | temporal_topology_inventory.py:204-223 | > 7.0 / < 3.0 (silent middle) |
| N11 | consortium/ontology_layer.py:184 | coherence_score > 0.66 |
| N12, N13 | knowledge_archaeology/playground.py:326, :574 | > 0.6 (same literal twice) |
| N14 | consortium/audit/calibration_aggregator.py:40-42 | 0.7 / 0.5 floors (comment: "conservative by default") |
| N15 | consortium/audit/calibration_aggregator.py:188-189 | prior 0.75 ("generic prior"); clamp 0.30 / 0.99 |
| N16 | consortium/embodied_sensor.py:65-76 | epi confidence ceilings (per-value rationale in comments; values not derived) |
| N19 | convergence_forge.py:32 | THETA_DIVERSITY 0.3 |
| N20 | testing/emergence_forge_v3.py:166-175 | 0.5 / 0.7 / 0.3 (same literals in emergence_forge.py; not marked here) |

Not covered (no threshold): N4, N17, N18, N21-N25 (booleans, vocabularies, sign at zero).

Not covered (not reached): un-triaged search hits named in the Kimi return, and the ~1,500 candidate lines in the 105-repo sweep (JinnZ2 `dispatch/work/BINARY_SWEEP/`). The blanket rule applies to them as read; marking them is open work.

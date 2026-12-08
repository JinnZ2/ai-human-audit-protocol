#!/usr/bin/env bash
# Rebuild the four study-aperture records in this folder. CC0.
# Needs a study-aperture checkout:  SA=/path/to/study-aperture bash build.sh
# Pinned: study-aperture ef06bd8eafa1255a5df12839f92297384704682b
# Read 2026-12-08 through a fetch tool that returns a model-written summary
# of the page, not verbatim text. Every FULL_TEXT depth below names the
# sections that summary covered; nothing was read word for word.
set -eu
: "${SA:?set SA to a study-aperture checkout}"
D=$(cd "$(dirname "$0")" && pwd)
A="python3 -I $SA/assess.py"
FT="sections returned by a fetch tool as a model-written summary, not verbatim text"

# ------------------------------------------------------------------ S1
F=$D/s1_kim2026_scaling_agent_systems.json; rm -f "$F"
U=https://arxiv.org/abs/2512.08296
$A init --file $F --title "Kim et al. (2026): Towards a Science of Scaling Agent Systems" \
  --type EMPIRICAL --citation "arXiv 2512.08296 v3 (Apr 2026); $U" \
  --materials "Abstract, Section 1, Section 3 and the limitations section, through a fetch tool (model-written summary). Tables, appendices, per-benchmark results and code NOT read." \
  --context "Asked by the operator 2026-12-08: what studies find on agent communication and coordination. Routed to WO-COOP (when hierarchy is needed; cooperation across unequal abilities). No decision owner beyond the operator."
$A source --file $F --id S1 --location "$U" --depth FULL_TEXT \
  --sections "abstract,section 1,section 3,limitations" --detail "$FT" \
  --basis "Abstract, Section 1, Section 3 and the limitations section, through a fetch tool"
$A design --file $F --check selection --state CHECKED --source "$U" \
  --finding "260 configurations, 6 benchmarks, 5 architectures (single agent, independent, centralized, decentralized, hybrid), 3 model families. Within a configuration all agents share one base model; 13 heterogeneous configurations only, called preliminary."
$A design --file $F --check uncertainty --state CHECKED --source "$U" \
  --finding "Bootstrap (10,000) stated. SWE-bench Verified and Terminal-Bench use 20-instance subsets; other benchmarks 50-100. Seeds not stated in the sections read."
$A claim --file $F --id C1 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT --central \
  --text "Independent multi-agent systems amplify trace-level errors about 17.2x against a single agent; centralized systems about 4.4x" \
  --evidence "abstract; section 1" --rests-on "S1:section 1" \
  --measurand "error amplification at trace level, by architecture" \
  --range "homogeneous base model per configuration; 6 benchmarks" \
  --falsifiers "A replication with heterogeneous base models in one configuration shows independent and centralized amplification within each other's interval." \
  --source "$U"
$A claim --file $F --id C2 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT \
  --text "Centralized coordination gains about +80.8% on decomposable financial reasoning; decentralized about +9.2% on web navigation; on sequential planning every multi-agent architecture loses 39-70%" \
  --evidence "abstract; section 1" --rests-on "S1:section 1" \
  --measurand "task score relative to single agent, by task structure and architecture" \
  --falsifiers "The sequential-planning loss disappears when the 20-instance subsets are replaced by full benchmarks." \
  --source "$U"
$A claim --file $F --id C3 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT \
  --text "Above about 45% single-agent accuracy, adding agents gives negative returns (beta -0.236, p 0.004)" \
  --evidence "abstract; section 1" --rests-on "S1:section 1" \
  --measurand "marginal return of multi-agent coordination vs single-agent baseline accuracy" \
  --falsifiers "The coefficient loses sign or significance when task-grounded capability replaces the benchmark accuracy measure." \
  --source "$U"
$A claim --file $F --id C4 --label DERIVED --support UNDETERMINED --grade UNDECLARED \
  --text "A mixed-effects model predicts the best architecture for held-out configurations 87% of the time (cross-validated R2 0.373, 0.413 with task-grounded capability)" \
  --evidence "abstract" --rests-on "S1:abstract" \
  --falsifiers "Held-out prediction on configurations with heterogeneous base models falls to the majority-class rate." \
  --source "$U"
$A tool --file $F --id T09 --card 09 --state RUN --source "$U" \
  --output "Control present: single-agent system (SAS) at matched model and budget is the baseline for every architecture."
$A tool --file $F --id T03 --card 03 --state DECLINED --source "$U" \
  --declined-reason "Author and affiliation lists were not read; no independence claim across S1-S4 is made."

# ------------------------------------------------------------------ S2
F=$D/s2_zhang2025_overvaluing_debate.json; rm -f "$F"
U=https://arxiv.org/abs/2502.08788
$A init --file $F --title "Zhang et al. (2025): Stop Overvaluing Multi-Agent Debate" \
  --type EMPIRICAL --citation "arXiv 2502.08788 v3 (June 2025); $U" \
  --materials "Abstract only, through a fetch tool (model-written summary). Body, tables and numbers NOT read." \
  --context "Same request as S1. Routed to WO-COOP part A (cooperation across unequal abilities: does mixing model families help?)."
$A source --file $F --id S1 --location "$U" --depth ABSTRACT \
  --basis "Abstract only, through a fetch tool"
$A claim --file $F --id C1 --label OBSERVED --support UNTESTED --grade UNDECLARED --central \
  --text "Across 5 debate methods, 9 benchmarks and 4 models, multi-agent debate often fails to beat chain-of-thought and self-consistency at equal budget" \
  --evidence "abstract" --rests-on "S1" \
  --falsifiers "The body's tables show debate above both baselines on most benchmark-model pairs." \
  --source "$U"
$A claim --file $F --id C2 --label OBSERVED --support UNTESTED --grade UNDECLARED \
  --text "Model heterogeneity is described as a 'universal antidote' that improves debate" \
  --evidence "abstract; no numbers seen" --rests-on "S1" \
  --falsifiers "The heterogeneous-debate gain is inside the run-to-run spread." \
  --source "$U"
$A tool --file $F --id T09 --card 09 --state RUN --source "$U" \
  --output "Control named in the abstract: single-agent CoT and Self-Consistency. Budget matching not seen."

# ------------------------------------------------------------------ S3
F=$D/s3_kim2025_correlated_errors.json; rm -f "$F"
U=https://arxiv.org/abs/2506.07962
$A init --file $F --title "Kim, Garg, Peng & Garg (2025): Correlated Errors in Large Language Models" \
  --type EMPIRICAL --citation "arXiv 2506.07962; PMLR v267 (ICML 2025); $U" \
  --materials "Abstract, introduction, results summary and limitations, through a fetch tool (model-written summary). Per-model tables and regressions NOT read." \
  --context "Same request as S1. Routed to the independence question in WO-COOP and WO-CORR: does counting vendors count independent checks?"
$A source --file $F --id S1 --location "$U" --depth FULL_TEXT \
  --sections "abstract,introduction,results,limitations" --detail "$FT" \
  --basis "Abstract, introduction, results summary and limitations, through a fetch tool"
$A design --file $F --check selection --state CHECKED --source "$U" \
  --finding "HF leaderboard 349 models x 12,032 questions; HELM 71 models x 14,042 questions; resume screening with 20 LLMs. Multiple-choice only."
$A claim --file $F --id C1 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT --central \
  --text "When two models both answer wrong, they pick the same wrong answer about 60% of the time on HELM (chance about 1/3)" \
  --evidence "results" --rests-on "S1:results" \
  --measurand "agreement on the wrong option given both wrong" \
  --range "multiple-choice benchmarks; wrong answers treated as interchangeable when computing chance" \
  --falsifiers "With an answer-popularity baseline (not uniform chance) the excess agreement disappears." \
  --source "$U"
$A claim --file $F --id C2 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT \
  --text "Shared developer, shared architecture, larger size and higher accuracy each raise error agreement; these features explain 34-62% of it" \
  --evidence "results" --rests-on "S1:results" \
  --measurand "error agreement regressed on model features" \
  --falsifiers "Within one developer the architecture and size effects vanish." \
  --source "$U"
$A claim --file $F --id C3 --label OBSERVED --support UNDETERMINED --grade UNDECLARED \
  --text "An LLM used as judge inflates scores of less accurate models from its own provider" \
  --evidence "results" --rests-on "S1:results" \
  --falsifiers "Judge bias toward the same provider is absent when the judged answers are blinded for style." \
  --source "$U"
$A tool --file $F --id T09 --card 09 --state RUN --source "$U" \
  --output "Control: agreement expected by chance among wrong options. The choice of chance model is the weak point (see C1 falsifier)."
$A decide --file $F --id D1 --state UNRESOLVED \
  --text "Should a check by a second model family count as an independent check in WO-COOP / WO-CORR, or does it need a stated decorrelation basis?"

# ------------------------------------------------------------------ S4
F=$D/s4_tieman2026_process_diversity.json; rm -f "$F"
U=https://arxiv.org/abs/2609.03422
$A init --file $F --title "Tieman & Markou (2026): Inferred Generative-Process Diversity Predicts Correlated Failure Across Language Models" \
  --type EMPIRICAL --citation "arXiv 2609.03422; $U" \
  --materials "Abstract, methods summary, results and limitations, through a fetch tool (model-written summary). Code, per-benchmark tables and compressor details NOT read." \
  --context "Same request as S1. Routed to the same independence question as S3: is there a measurable proxy for decorrelation better than vendor name?"
$A source --file $F --id S1 --location "$U" --depth FULL_TEXT \
  --sections "abstract,methods,results,limitations" --detail "$FT" \
  --basis "Abstract, methods summary, results and limitations, through a fetch tool"
$A design --file $F --check selection --state CHECKED --source "$U" \
  --finding "38 models, about 190k generations, 10 closed-form benchmarks."
$A claim --file $F --id C1 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT --central \
  --text "Distance between models' inferred generative processes (compression distance on outputs, residualised against a byte-shuffle control) predicts lower shared failure: partial Spearman -0.216 [-0.309, -0.122], negative on all 10 benchmarks" \
  --evidence "results" --rests-on "S1:results" \
  --measurand "pairwise shared-failure rate vs inferred process distance" \
  --range "closed-form benchmarks; PPMd compressor" \
  --falsifiers "The association loses sign under other compressors (the authors report it weaker under bzip2/gzip)." \
  --source "$U"
$A claim --file $F --id C2 --label OBSERVED --support PARTIALLY_SUPPORTED --grade MEASURED_PRESENT \
  --text "Semantic distance between outputs does not reduce shared failure (+0.160); process-diverse ensembles give fewer majority-vote errors (11.4 vs 12.7 per 100, difference -1.26 [-2.17, -0.35])" \
  --evidence "results" --rests-on "S1:results" \
  --measurand "majority-vote error per 100 items, diverse vs matched ensembles" \
  --falsifiers "The ensemble difference crosses zero on a held-out benchmark set." \
  --source "$U"
$A claim --file $F --id C3 --label PROPOSED --support UNTESTED --grade UNDECLARED \
  --text "Whether the association carries over to multi-agent systems is stated by the authors as a hypothesis for future work" \
  --evidence "limitations" --rests-on "S1:limitations" \
  --falsifiers "A multi-agent replication finds no relation between process distance and shared failure." \
  --source "$U"
$A tool --file $F --id T09 --card 09 --state RUN --source "$U" \
  --output "Control: byte-shuffled outputs give the compression baseline that the process distance is residualised against."

for f in "$D"/s*.json; do
  $A check --file "$f"
  $A report --file "$f" > "${f%.json}.report.md"
done

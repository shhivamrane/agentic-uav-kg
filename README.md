# Evidence-aware knowledge graph for agentic UAV intelligence

Companion data for the survey *Realizing Agentic UAVs: Foundations, Communications, and Fundamental Trade-offs* (S. Rane and D. Jeya Mala).

## Contents

| Path | What it is |
|---|---|
| `data/coding_v3.csv` | One row per reference (197). Coding of every UAV study against the schema below. |
| `data/results_evidence.csv` | Quantitative results reported by the studies (survey Table 14), with their setting. |
| `data/refs_meta.json` | Crossref / arXiv metadata fetched for the original reference list. |
| `outputs/agentic_uav_kg.graphml`, `.json` | The graph: 430 nodes of 17 types, 1,920 edges of 14 relation types. |
| `outputs/*.csv` | Family-by-layer counts, hardware share per family, community stability over 20 seeds. |
| `build_kg.py` | Rebuilds the graph and recomputes every statistic quoted in the paper. |
| `scripts/fetch_meta.py`, `scripts/verify_titles.py` | Reference metadata retrieval and title verification against Crossref and arXiv. |

Run `python build_kg.py` (pandas, networkx 3, scikit-learn).

## Coding scheme (`coding_v3.csv`)

| Column | Values |
|---|---|
| `role` | S = UAV-specific study, F = foundational paper, V = survey, T = simulator, benchmark or standard |
| `family` | VB value-based, AC actor-critic, MARL, HRL hierarchical, MBRL model-based, META meta-RL/transfer, S2R sim-to-real, SAFE safe/constrained, ROB adversarially robust, OFF offline, FED federated, LLM LLM-driven agentic |
| `algo` | Algorithm name; `(no-RL)` marks agentic systems without RL |
| `layers` | L1 control, L2 navigation, L3 mission/swarm, L4 communication, L5 semantic/agentic (`;`-separated) |
| `action` | D discrete, C continuous, H hybrid |
| `agents`, `obs` | 1 or M; F full or P partial observability |
| `comm` | N no communication model, I ideal links, S analytical channel model, R impaired links (delay, loss, jamming, spoofing) |
| `valid` | Sim, HIL, Both (sim + real), Real |
| `platform`, `safety` | Q quadrotor/multirotor, FW fixed-wing, G generic; none, pen (reward penalty), con (constraint), shield, rob (robust training) |
| `joint` | Y if physical and communication decisions are made jointly |
| `conf` | Coder confidence: H, M, L |

## Provenance and validation

Coding round v1 was prepared with LLM assistance from titles, abstracts and the authors' per-study notes. v2 applied the final corpus (21 references removed, 29 added). v3 corrected one study (Alam et al. 2026 sets communication parameters). Every edge records its provenance (`coding-v3`, `survey Table 14`, or `derived`) and the coder's confidence. Inter-coder agreement on a random sample: **to be filled in by the authors**.

## Licence

**To be chosen by the authors** (CC BY 4.0 is common for survey data).

## Bibliometric layer (Section 3.5, Fig. "timeline")

`outputs/bibliometric/` holds the Crossref-based map of the field used for the coverage check:
`bibliometric_funnel.json` (screening counts), `bibliometric_corpus.csv` (2,701 screened papers with cluster ids; cluster k in the file is C(k+1) in the paper),
`bibliometric_clusters.csv` (the ten clusters of 30+ papers, with the number of coded studies in each) and the timeline figure.
`scripts/bibliometric_layer.py` repeats the harvest; Crossref's index changes, so a re-run gives slightly different counts.

"""Rebuild the evidence-aware knowledge graph of the survey
"Realizing Agentic UAVs: Foundations, Communications, and Fundamental Trade-offs"
and recompute every statistic quoted in the paper.

Usage:  python build_kg.py            (reads data/coding_v3.csv and data/results_evidence.csv,
                                       writes outputs/ next to this script)
Needs:  pandas, networkx (>=3.0), scikit-learn
"""
from pathlib import Path
import collections, itertools, json
import pandas as pd
import networkx as nx
from networkx.algorithms import community as nxc
from sklearn.metrics import normalized_mutual_info_score as nmi

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "outputs"
OUT.mkdir(exist_ok=True)

c = pd.read_csv(DATA / "coding_v3.csv", dtype=str).fillna("-")
R = pd.read_csv(DATA / "results_evidence.csv", dtype=str)
S = c[c.role == "S"].copy()
S["evidence"] = S.valid.map({"Real": "E3 real flight", "Both": "E2 sim+real", "HIL": "E2 sim+real", "Sim": "E1 simulation"})
S["real"] = S.valid.isin(["Real", "Both", "HIL"])

REL = dict(family="USES_FAMILY", algo="USES_ALGORITHM", layers="ACTS_AT_LAYER", action="ACTION_SPACE", agents="AGENTS",
           obs="OBSERVABILITY", comm="COMM_MODEL", valid="VALIDATED_IN", platform="PLATFORM", safety="SAFETY", joint="JOINT_PHYS_COMM")
NTYPE = dict(family="Family", algo="Algorithm", layers="Layer", action="ActionSpace", agents="AgentCount", obs="Observability",
             comm="CommModel", valid="Validation", platform="Platform", safety="Safety", joint="Joint")
ROLE = {"S": "Study", "F": "Foundation", "V": "Survey", "T": "Tool"}

G = nx.MultiDiGraph()
for _, r in c.iterrows():
    G.add_node("P:" + r.key, type=ROLE[r.role], conf=r.conf)
    for col in REL:
        if r[col] in ("-", ""):
            continue
        for v in r[col].split(";"):
            G.add_node(f"{NTYPE[col]}:{v}", type=NTYPE[col])
            G.add_edge("P:" + r.key, f"{NTYPE[col]}:{v}", rel=REL[col], provenance="coding-v3", conf=r.conf)
for _, r in c[(c.algo != "-") & (c.family != "-")].iterrows():
    for a in r.algo.split(";"):
        G.add_edge(f"Algorithm:{a}", f"Family:{r.family}", rel="INSTANCE_OF", provenance="coding-v3")
for i, r in R.iterrows():
    G.add_node(f"Result:{i}", type="Result", text=r.result, setting=r.setting)
    G.add_edge("P:" + r.key, f"Result:{i}", rel="REPORTS", provenance="survey Table 14")
for _, r in S.iterrows():
    G.add_node("Evidence:" + r.evidence, type="EvidenceLevel")
    G.add_edge("P:" + r.key, "Evidence:" + r.evidence, rel="EVIDENCE_LEVEL", provenance="derived from VALIDATED_IN")

nt = collections.Counter(d["type"] for _, d in G.nodes(data=True))
et = collections.Counter(d["rel"] for _, _, d in G.edges(data=True))
print("corpus", len(c), dict(c.role.value_counts()))
print("graph", G.number_of_nodes(), "nodes of", len(nt), "types;", G.number_of_edges(), "edges of", len(et), "relation types")

X = pd.DataFrame([dict(key=r.key, fam=r.family, layer=L) for _, r in S.iterrows() for L in r.layers.split(";")])
fam_layer = pd.crosstab(X.fam, X.layer)
fam_val = S.groupby("family").agg(n=("key", "size"), real=("real", "sum"))
fam_val["real_share"] = (fam_val.real / fam_val.n).round(2)
print(fam_layer.to_string()); print(fam_val.T.to_string())
comm = S[S.layers.str.contains("L4")]
print("UAV studies", len(S), "hardware", int(S.real.sum()), f"({S.real.mean():.0%})")
print("communication-layer studies", len(comm), "hardware", int(comm.real.sum()))
print("joint physical+communication", int((S.joint == "Y").sum()), "hardware", int(((S.joint == "Y") & S.real).sum()))
MA = S[S.agents == "M"]
print("multi-agent", len(MA), "comm models", dict(MA.comm.value_counts()))
FAMS = ["VB", "AC", "MARL", "HRL", "MBRL", "META", "S2R", "SAFE", "ROB", "OFF", "FED", "LLM"]
LAYS = ["L1", "L2", "L3", "L4", "L5"]
FL = fam_layer.reindex(index=FAMS, columns=LAYS).fillna(0)
print("empty family-layer cells", int((FL == 0).values.sum()), "of", FL.size)

# Communities from problem attributes only (method family and algorithm excluded)
ATTR = {"ACTS_AT_LAYER", "ACTION_SPACE", "AGENTS", "OBSERVABILITY", "COMM_MODEL", "VALIDATED_IN", "PLATFORM", "SAFETY", "JOINT_PHYS_COMM"}
feats = {r.key: {v for _, v, d in G.out_edges("P:" + r.key, data=True) if d["rel"] in ATTR} for _, r in S.iterrows()}
keys = list(feats); Si = S.set_index("key")
fam = [Si.family[k] for k in keys]
lay = [("L4" if "L4" in Si.layers[k] else Si.layers[k].split(";")[-1]) for k in keys]

def communities(th, seed):
    SG = nx.Graph(); SG.add_nodes_from(keys)
    for a, b in itertools.combinations(keys, 2):
        j = len(feats[a] & feats[b]) / len(feats[a] | feats[b])
        if j >= th:
            SG.add_edge(a, b, weight=j)
    cm = nxc.louvain_communities(SG, weight="weight", seed=seed)
    lab = {k: i for i, x in enumerate(cm) for k in x}; y = [lab[k] for k in keys]
    return cm, nxc.modularity(SG, cm, weight="weight"), nmi(fam, y), nmi(lay, y)

rows = [dict(seed=s, k=len(cm), Q=Q, nmi_family=a, nmi_layer=b) for s in range(20) for cm, Q, a, b in [communities(0.5, s)]]
CR = pd.DataFrame(rows); print(CR[["k", "Q", "nmi_family", "nmi_layer"]].agg(["min", "max"]).round(3).to_string())
for th in (0.4, 0.6):
    cm, Q, a, b = communities(th, 0)
    print(f"threshold {th}: k={len(cm)} Q={Q:.3f} NMI family={a:.3f} layer={b:.3f}")

fam_layer.to_csv(OUT / "family_by_layer.csv"); fam_val.to_csv(OUT / "validation_by_family.csv"); CR.to_csv(OUT / "community_nmi_20seeds.csv", index=False)
H = nx.DiGraph()
for n, d in G.nodes(data=True): H.add_node(n, **{k: str(v) for k, v in d.items()})
for u, v, d in G.edges(data=True): H.add_edge(u, v, **{k: str(x) for k, x in d.items()})
nx.write_graphml(H, OUT / "agentic_uav_kg.graphml")
json.dump(nx.node_link_data(G, edges="edges"), open(OUT / "agentic_uav_kg.json", "w"), default=str)

"""Bibliometric layer of Section 3.5: Crossref harvest, title screen, bibliographic coupling, Louvain clusters.
Usage: python scripts/bibliometric_layer.py   (writes outputs/bibliometric/*)
Needs: requests, pandas, numpy, scipy, networkx. Crossref results change over time, so counts will drift slightly."""
import json, re, math, collections, pathlib, requests, numpy as np, pandas as pd, networkx as nx
from scipy import sparse
OUT = pathlib.Path(__file__).resolve().parents[1] / "outputs" / "bibliometric"; OUT.mkdir(parents=True, exist_ok=True)
QUERIES = ["reinforcement learning UAV", "reinforcement learning drone", "reinforcement learning unmanned aerial vehicle",
           "reinforcement learning quadrotor", "multi-agent reinforcement learning UAV swarm", "deep Q-network UAV"]
raw = []
for q in QUERIES:
    for off in (0, 1000, 2000):
        p = {"query.bibliographic": q, "filter": "from-pub-date:2016-01-01,until-pub-date:2026-12-31,type:journal-article,type:proceedings-article",
             "rows": 1000, "offset": off, "sort": "relevance", "order": "desc",
             "select": "DOI,title,issued,type,container-title,reference,is-referenced-by-count"}
        raw += requests.get("https://api.crossref.org/works", params=p, headers={"User-Agent": "agentic-uav-kg/0.1"}, timeout=120).json()["message"]["items"]
rows = {}
for r in raw:
    d = (r.get("DOI") or "").lower()
    if d: rows[d] = dict(doi=d, title=" ".join(r.get("title") or []), year=((r.get("issued", {}).get("date-parts") or [[None]])[0][0]),
                         venue=" ".join(r.get("container-title") or []), cites=r.get("is-referenced-by-count", 0),
                         refs=[(x.get("DOI") or "").lower() for x in (r.get("reference") or []) if x.get("DOI")])
df = pd.DataFrame(rows.values())
df1 = df[~df.title.str.contains(r"^(?:retract|retraction|correction|erratum|corrigendum|withdrawn)", case=False) & df.title.str.len().gt(10)]
df1 = df1[df1.year.between(2016, 2026)]
rl = re.compile(r"reinforcement learning|\bQ-learning|\bDQN\b|deep Q|actor[- ]critic|\bPPO\b|\bDDPG\b|\bTD3\b|\bSAC\b|soft actor|MADDPG|MAPPO|QMIX|policy gradient|\bDRL\b|\bMARL\b", re.I)
uav = re.compile(r"\bUAVs?\b|drone|unmanned aerial|quadrotor|quadcopter|multirotor|\bUAS\b|aerial", re.I)
mask = df1.title.apply(lambda t: bool(rl.search(t)) and bool(uav.search(t)))
scr = df1[mask & df1.refs.str.len().ge(5)].reset_index(drop=True)
allrefs = {d: i for i, d in enumerate(sorted({x for r in scr.refs for x in r}))}
ij = [(i, allrefs[x]) for i, r in enumerate(scr.refs) for x in set(r)]
M = sparse.csr_matrix((np.ones(len(ij)), tuple(zip(*ij))), shape=(len(scr), len(allrefs)))
C = (M @ M.T).tocoo(); deg = np.asarray(M.sum(1)).ravel()
G = nx.Graph(); G.add_edges_from((i, j, {"weight": v / math.sqrt(deg[i] * deg[j])}) for i, j, v in zip(C.row, C.col, C.data) if i < j and v >= 3)
comms = sorted(nx.community.louvain_communities(G, weight="weight", seed=7), key=len, reverse=True)
lab = {n: k for k, c in enumerate(comms) for n in c}
scr["cluster"] = scr.index.map(lambda i: lab.get(i, -1))
funnel = dict(raw=len(raw), unique_doi=len(df), after_retraction_year=len(df1), title_screen=int(mask.sum()), with_5_refs=len(scr),
              coupled=G.number_of_nodes(), communities=len(comms), modularity=round(nx.community.modularity(G, comms, weight="weight"), 2),
              clusters_ge30=sum(len(c) >= 30 for c in comms))
json.dump(funnel, open(OUT / "bibliometric_funnel_rerun.json", "w"), indent=1)
scr[["doi", "title", "year", "venue", "cites", "cluster"]].to_csv(OUT / "bibliometric_corpus_rerun.csv", index=False)
print(funnel)

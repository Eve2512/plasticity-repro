"""Finding 2 in the main runs: does the paper's Finding 2 (best endpoint != most plastic) show in our runs?
Combined-game curve per model: both games, both lineages pooled per checkpoint; cost = mean lineage
learning cost on Hex + mean on Go (a model's cost to learn both games)."""
import itertools, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))
from plasticity.fit import fit_saturation
from plasticity.psat import plasticity_to_saturation
from plasticity.bootstrap import bootstrap_psat
from plasticity.significance import rise_p_value

MODELS = {
    "Sonnet 5.5 (high)": (["sonnet_reflect_high", "sonnet_reflect_high_rep2"], ["go_sonnet_reflect_high", "go_sonnet_reflect_high_rep2"]),
    "Haiku 5.5 (high)": (["hex_haiku_reflect_high", "hex_haiku_reflect_high_rep2"], ["go_haiku_reflect_high", "go_haiku_reflect_high_rep2"]),
    "GLM 5.3 (high)": (["hex_glm_reflect_high", "hex_glm_reflect_high_rep2"], ["go_glm_reflect_high", "go_glm_reflect_high_rep2"]),
    "Sonnet 5.5 (medium)": (["lineage_a2", "sonnet_medium_rep2"], ["go_sonnet_medium", "go_sonnet_medium_rep2"]),
    "Haiku 5.5 (medium)": (["hex_haiku_medium_rep2"], ["go_haiku_medium", "go_haiku_medium_rep2"]),
}
SONNET = {"in": 2.0, "out": 10.0}

def cps(n): return json.loads((ROOT / "runs" / n / "results.json").read_text())["checkpoints"][:11]

tok = defaultdict(lambda: [0, 0])  # (run, checkpoint) -> learning-phase input, output tokens
for l in open(ROOT / "export/agent-plasticity-hex-go/data/calls.jsonl"):
    r = json.loads(l)
    if r["phase"] in ("train", "reflect"):
        t = tok[(r["run_id"], r["checkpoint"])]; t[0] += r["input_tokens"]; t[1] += r["output_tokens"]

def cost_curve(n, uniform):
    if not uniform: return np.array([c["cost_cumulative"] for c in cps(n)])
    per = [tok[(n, t)][0] * SONNET["in"] / 1e6 + tok[(n, t)][1] * SONNET["out"] / 1e6 for t in range(len(cps(n)))]
    return np.concatenate([[0], np.cumsum(per)[:-1]])

def curve(hex_runs, go_runs, uniform=False, drop0=False):
    T = 11
    pts = np.zeros(T); gms = np.zeros(T); cost = np.zeros(T)
    for runs in (hex_runs, go_runs):
        cost += np.mean([cost_curve(n, uniform)[:T] for n in runs], axis=0)
        for n in runs:
            for c in cps(n):
                pts[c["t"]] += c["id"]["points"]; gms[c["t"]] += c["id"]["games"]
    if drop0:  # restart the curve at checkpoint 1
        pts, gms, cost = pts[1:], gms[1:], cost[1:] - cost[1]
    return cost, pts, gms

def psat(cost, pts, gms, boot=False):
    fit = fit_saturation(cost, pts, gms); res = plasticity_to_saturation(fit, cost)
    out = {"psat": res.value, "kind": res.kind, "p": rise_p_value(fit, pts, gms)}
    if boot:
        b = bootstrap_psat(fit, cost, gms, n_boot=300)
        out["ci"] = (b.low, b.high) if hasattr(b, "low") else b
    return out

rows = []
print("| Model | Checkpoint 0 | Final (cp 10) | Late mean (3-10) | Learning cost, both games | P_sat (paper pricing) | rise p | P_sat, checkpoint 0 dropped | P_sat, one price for all |")
print("|---|---|---|---|---|---|---|---|---|")
for m, (h, g) in MODELS.items():
    cost, pts, gms = curve(h, g); s = 100 * pts / gms
    a = psat(cost, pts, gms, boot=True); d = psat(*curve(h, g, drop0=True)); u = psat(*curve(h, g, uniform=True))
    rows.append((m, s[0], s[-1], 100 * pts[3:].sum() / gms[3:].sum(), a, d, u))
    ci = a.get("ci"); ci = f" [{ci[0]:.0f}, {ci[1]:.0f}]" if isinstance(ci, tuple) else ""
    print(f"| {m} | {s[0]:.0f} % | {s[-1]:.0f} % | {rows[-1][3]:.0f} % | ${cost[-1]:.2f} | {a['psat']:.0f} ({a['kind']}){ci} | {a['p']:.2g} | {d['psat']:.0f} ({d['kind']}) | {u['psat']:.0f} ({u['kind']}) |")

print("\nPer lineage pairing (high-effort models only): which model has the best final score and which the highest P_sat")
hi = {m: v for m, v in MODELS.items() if "high" in m}
flips = 0; combos = 0; best_final = defaultdict(int); best_psat = defaultdict(int)
for pick in itertools.product(*[list(itertools.product(range(len(h)), range(len(g)))) for h, g in hi.values()]):
    res = {}
    for (m, (h, g)), (i, j) in zip(hi.items(), pick):
        cost, pts, gms = curve([h[i]], [g[j]])
        res[m] = (100 * pts[-1] / gms[-1], psat(cost, pts, gms)["psat"])
    bf = max(res, key=lambda k: res[k][0]); bp = max(res, key=lambda k: res[k][1])
    best_final[bf] += 1; best_psat[bp] += 1; combos += 1; flips += bf != bp
print(f"{combos} pairings; best final: {dict(best_final)}; highest P_sat: {dict(best_psat)}; best != most plastic in {flips}")

print("\nStarts below, ends above (per game, high effort, both lineages pooled; checkpoint 0 vs checkpoint 10 and late 3-10)")
for gi, game in enumerate(("Hex", "Go")):
    sc = {}
    for m, v in hi.items():
        runs = v[gi]; c = [cps(n) for n in runs]
        f = lambda ts: 100 * sum(x[t]["id"]["points"] for x in c for t in ts) / sum(x[t]["id"]["games"] for x in c for t in ts)
        sc[m] = (f([0]), f([10]), f(range(3, 11)))
    for a, b in itertools.permutations(sc, 2):
        if sc[a][0] < sc[b][0] and sc[a][2] > sc[b][2]:
            print(f"  {game}: {a} starts {sc[a][0]:.0f} % < {b} {sc[b][0]:.0f} %, late {sc[a][2]:.0f} % > {sc[b][2]:.0f} % (final {sc[a][1]:.0f} vs {sc[b][1]:.0f})")
    print(f"  {game} scores (cp0, cp10, late):", {k: tuple(round(x) for x in v) for k, v in sc.items()})

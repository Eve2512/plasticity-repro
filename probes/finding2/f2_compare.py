"""Finding 2 analysis (no API). Held-out ID vs the 1M-node engine, plan D fresh openings.
Sonnet: replays of hex_sonnet_high_fresh(_rep2) inventories (f2/sonnet1, f2/sonnet2).
Opus: f2/opus_empty (checkpoint 0, empty inventory) and, once run, runs/f2_opus_hard_1/_2.
Openings as the unit: an opening's score is its mean over a model's games on it."""
import json, random, sys
from math import comb
from pathlib import Path

S = Path(__file__).resolve().parent / "f2"
RUNS = Path(__file__).resolve().parent / "runs"  # f2_lineage.py keeps its runs in this folder
SONNET = [S / "sonnet1", S / "sonnet2"]
OPUS = [RUNS / "f2_opus_hard_1"]
START, END = (0,), (3, 4, 5)


def games(d, t):
    out = {}
    for f in sorted((d / "games" / f"checkpoint_{t:03d}" / "id").glob("*.json")):
        g = json.loads(f.read_text()); r = g["result"]
        out[(t, " ".join(g["opening"]), r["actor"])] = (r["score"], r["end_reason"] != "finished")
    return out


def per_opening(dirs, ts):
    acc = {}
    for d in dirs:
        for t in ts:
            for k, (s, _) in games(d, t).items():
                acc.setdefault(k, []).append(s)
    return {k: sum(v) / len(v) for k, v in acc.items()}


def paired(a, b, draws=100_000):
    keys = sorted(set(a) & set(b)); d = [b[k] - a[k] for k in keys]
    pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d); m = pos + neg
    sign = min(1, 2 * sum(comb(m, i) for i in range(min(pos, neg) + 1)) / 2 ** m) if m else 1
    rng, obs = random.Random(0), abs(sum(d))
    hits = sum(abs(sum(x if rng.random() < .5 else -x for x in d)) >= obs - 1e-12 for _ in range(draws))
    return dict(n=len(keys), a=sum(a[k] for k in keys) / max(1, len(keys)), b=sum(b[k] for k in keys) / max(1, len(keys)),
                pos=pos, neg=neg, sign=sign, perm=(hits + 1) / (draws + 1))


def curve(dirs):
    rows = []
    for d in dirs:
        if not d.exists():
            continue
        pts = []
        for t in range(6):
            g = games(d, t)
            if g:
                pts.append(f"{sum(s for s, _ in g.values()):g}/{len(g)}" + (f" ({sum(u for _, u in g.values())} unfinished)" if any(u for _, u in g.values()) else ""))
        rows.append(f"  {d.name}: " + ", ".join(pts))
    return rows


print("Held-out ID vs 1M nodes, per checkpoint 0-5")
print("\n".join(curve(SONNET + [S / "opus_empty"] + OPUS)))
son0 = per_opening(SONNET, START)
opus0 = per_opening([S / "opus_empty"], START)  # lineage plays no held-out games at cp 0-2; f2_start.py has the 60-opening start test
r = paired(son0, opus0)
print(f"Start (cp 0): Sonnet {100*r['a']:.0f} %, Opus {100*r['b']:.0f} %; Opus better/worse {r['pos']}/{r['neg']} of {r['n']}, sign p {r['sign']:.2g}, perm p {r['perm']:.2g}")
sonE = per_opening(SONNET, END)
print(f"Sonnet end (cp 3-5): {100*sum(sonE.values())/max(1,len(sonE)):.0f} % on {len(sonE)} openings")
if any(d.exists() for d in OPUS):
    opE = per_opening([d for d in OPUS if d.exists()], END)
    r = paired(opE, sonE)
    print(f"End (cp 3-5): Opus {100*r['a']:.0f} %, Sonnet {100*r['b']:.0f} %; Sonnet better/worse {r['pos']}/{r['neg']} of {r['n']}, sign p {r['sign']:.2g}, perm p {r['perm']:.2g}")

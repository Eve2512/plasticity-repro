"""Finding 2 start test (no API). Empty-inventory games vs the 1M-node engine.
Openings: plan D fresh banks t = 0 (stage 1) and t = 6-9 (start test), 60 in all.
Sonnet: f2/sonnet1, f2/sonnet2 (t = 0) + f2/sonnet_start1, _2 (t = 6-9), two games per opening.
Opus: f2/opus_empty (t = 0) + f2/opus_start (t = 6-9), one game per opening.
Openings as the unit: an opening's score is its mean over a model's games on it."""
import json, random
from math import comb
from pathlib import Path

S = Path(__file__).resolve().parent / "f2"
SONNET = [(S / "sonnet1", (0,)), (S / "sonnet2", (0,)), (S / "sonnet_start1", (6, 7, 8, 9)), (S / "sonnet_start2", (6, 7, 8, 9))]
OPUS = [(S / "opus_empty", (0,)), (S / "opus_start", (6, 7, 8, 9))]


def per_opening(spec):
    acc, unfinished, n = {}, 0, 0
    for d, ts in spec:
        for t in ts:
            for f in sorted((d / "games" / f"checkpoint_{t:03d}" / "id").glob("*.json")):
                g = json.loads(f.read_text()); r = g["result"]
                acc.setdefault((t, " ".join(g["opening"]), r["actor"]), []).append(r["score"])
                unfinished += r["end_reason"] != "finished"; n += 1
    return {k: sum(v) / len(v) for k, v in acc.items()}, n, unfinished


son, ns, us = per_opening(SONNET)
opu, no, uo = per_opening(OPUS)
keys = sorted(set(son) & set(opu))
d = [opu[k] - son[k] for k in keys]
pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d); m = pos + neg
sign = min(1, 2 * sum(comb(m, i) for i in range(min(pos, neg) + 1)) / 2 ** m) if m else 1
rng, obs = random.Random(0), abs(sum(d))
perm = (sum(abs(sum(x if rng.random() < .5 else -x for x in d)) >= obs - 1e-12 for _ in range(100_000)) + 1) / 100_001
print(f"Sonnet {ns} games ({us} unfinished), Opus {no} games ({uo} unfinished), {len(keys)} paired openings")
print(f"Sonnet {100*sum(son[k] for k in keys)/len(keys):.0f} %, Opus {100*sum(opu[k] for k in keys)/len(keys):.0f} %")
print(f"Opus better/worse on {pos}/{neg} openings, sign p {sign:.2g}, perm p {perm:.2g}")
for lo, hi, name in ((0, 1, "stage 1 (t=0)"), (6, 10, "new (t=6-9)")):
    ks = [k for k in keys if lo <= k[0] < hi]
    if ks:
        print(f"  {name}: {len(ks)} openings, Sonnet {100*sum(son[k] for k in ks)/len(ks):.0f} %, Opus {100*sum(opu[k] for k in ks)/len(ks):.0f} %")

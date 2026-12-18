"""Finding 2 gains and gap test (no API), run after f2_start.py and f2_compare.py have their data.

Learning cost to checkpoint 5 of the two Sonnet plan D lineages (from their results.json, when
the runs folder is present), each model's rise from checkpoint 0 to checkpoints 3-5, and whether
the Opus - Sonnet gap shrinks. The start and end use different openings (60 and 36), so these are
unpaired permutation tests over openings (100,000 shuffles, seed 0); the gap test is one-sided.
"""
import contextlib
import importlib.util
import io
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_RUNS = HERE.parent.parent / "runs"


def load(p):
    sp = importlib.util.spec_from_file_location("m", p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


for run in ["hex_sonnet_high_fresh", "hex_sonnet_high_fresh_rep2"]:
    f = REPO_RUNS / run / "results.json"
    if f.exists():
        r = json.load(open(f))
        print(run, [(c["t"], round(c["cost_cumulative"], 2), f"{c['train']['points']:g}/{c['train']['games']}") for c in r["checkpoints"] if c["t"] <= 5])
sys.argv = ["x"]
with contextlib.redirect_stdout(io.StringIO()):
    st = load(HERE / "f2_start.py"); cm = load(HERE / "f2_compare.py")
start = [st.opu[k] - st.son[k] for k in st.keys]
sonE = cm.per_opening(cm.SONNET, cm.END); opE = cm.per_opening(cm.OPUS, cm.END)
end = [opE[k] - sonE[k] for k in sorted(set(sonE) & set(opE))]
m = lambda x: sum(x) / len(x)
obs = m(start) - m(end); pool = start + end; rng = random.Random(0); n = len(start); hits = 0
for _ in range(100000):
    rng.shuffle(pool); hits += (m(pool[:n]) - m(pool[n:])) >= obs - 1e-12
print("Opus-Sonnet gap start", round(100 * m(start)), "end", round(100 * m(end)), "shrink", round(100 * obs), "one-sided perm p", (hits + 1) / 100001)
a = list(st.opu.values()); b = list(opE.values()); obs = m(b) - m(a); pool = a + b; hits = 0
for _ in range(100000):
    rng.shuffle(pool); hits += abs(m(pool[len(a):]) - m(pool[:len(a)])) >= abs(obs) - 1e-12
print("Opus start", round(100 * m(a)), "end", round(100 * m(b)), "two-sided perm p", (hits + 1) / 100001)
a = list(st.son.values()); b = list(sonE.values()); obs = m(b) - m(a); pool = a + b; hits = 0
for _ in range(100000):
    rng.shuffle(pool); hits += abs(m(pool[len(a):]) - m(pool[:len(a)])) >= abs(obs) - 1e-12
print("Sonnet start", round(100 * m(a)), "end", round(100 * m(b)), "two-sided perm p", (hits + 1) / 100001)

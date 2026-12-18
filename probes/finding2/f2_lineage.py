"""Finding 2 probe: a normal run_hex.py lineage whose held-out ID games
are played against the alpha-beta engine at 1M nodes per move instead of the training levels.
Held-out ID is played only at checkpoints 3-5 (checkpoint 0 comes from the start test, 1-2 are not
used by the tests) and OOD games are dropped. Training games and reflection are unchanged.
Arguments are passed to run_hex.py.

    .venv/bin/python probes/finding2/f2_lineage.py --game hex --model anthropic/claude-opus-5.5 ...
"""

import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the repository
LEVEL = 1_000_000
ID_AT = {3, 4, 5}

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    import harness.runner as R

    original = R._jobs

    def jobs_hard_id(banks, t, run_dir, cfg):
        jobs = [replace(j, opponent_level=LEVEL) if j.split == "id" else j for j in original(banks, t, run_dir, cfg)
                if j.split == "train" or (j.split == "id" and t in ID_AT)]
        print(f"checkpoint {t}: {sum(j.split == 'train' for j in jobs)} train, {sum(j.split == 'id' for j in jobs)} held-out, levels {sorted({j.opponent_level for j in jobs if j.split == 'id'})}", flush=True)
        return jobs

    R._jobs = jobs_hard_id
    import importlib.util, json
    spec = importlib.util.spec_from_file_location("run_hex", ROOT / "scripts" / "run_hex.py")
    run_hex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_hex)

    def private_report(results, run_dir, out):
        # run_hex writes reports/10_<name>.md inside the repo and divides by zero for checkpoints
        # without held-out games; keep a short summary in this folder instead.
        rows = [{"t": c["t"], "cost_cumulative": round(c["cost_cumulative"], 3),
                 **{s: f"{c[s]['points']:g}/{c[s]['games']}" for s in ("train", "id") if c[s]["games"]},
                 "unfinished": sum(c[s]["unfinished"] for s in ("train", "id", "ood")),
                 "reflection": None if c.get("reflection") is None else c["reflection"]["accepted"]}
                for c in results["checkpoints"]]
        dest = Path(__file__).resolve().parent / "f2" / f"{run_dir.name}_summary.json"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(json.dumps({"billed": results["billed"], "learning_cost": results["learning_cost"],
                                    "stopped": results["stopped"], "rows": rows}, indent=1))
        print("\n".join(json.dumps(r) for r in rows))

    run_hex.report = private_report
    run_hex.ROOT = Path(__file__).resolve().parent  # so "wrote <out>" resolves outside the repo
    sys.exit(run_hex.main(sys.argv[1:]))

"""Finding 2 probe: held-out ID games at a chosen opponent level.

Plays the 12 plan D fresh held-out ID openings of each given checkpoint with either a lineage's
saved inventory for that checkpoint (--source <run>) or an empty inventory (--source empty),
against the alpha-beta engine at --level nodes per move (default 1M, the OOD level).
Held-out games are never shown to reflection, so this is what the lineage would have scored
had its held-out opponent been that level. Actor effort medium, thinking summarized (plan D).

    .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-sonnet-5.5 \
        --source hex_sonnet_high_fresh --checkpoints 0 1 2 3 4 5 --out sonnet1 --cap 4 --yes
"""

import argparse
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the repository
sys.path.insert(0, str(ROOT))
from envs.games import GAMES  # noqa: E402
from harness.anthropic_model import BILLING, ModelSpec  # noqa: E402
from harness.inventory import empty_inventory  # noqa: E402
from harness.keys import load_key  # noqa: E402
from harness.ledger import BudgetExceeded, Ledger  # noqa: E402
from harness.runner import RunConfig, _jobs, _play_checkpoint  # noqa: E402
from harness.scripted import first_legal_factory  # noqa: E402

N = {"train": 0, "id": 12, "ood": 0}
HERE = Path(__file__).resolve().parent / "f2"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=sorted(BILLING))
    ap.add_argument("--source", required=True)
    ap.add_argument("--checkpoints", type=int, nargs="+", required=True)
    ap.add_argument("--level", type=int, default=1_000_000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cap", type=float, required=True)
    ap.add_argument("--workers", type=int, default=4)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry", action="store_true")
    mode.add_argument("--yes", action="store_true")
    args = ap.parse_args()
    out = HERE / (args.out + ("_dry" if args.dry else ""))
    if out.exists():
        sys.exit(f"{out} exists; move it away first")
    spec = GAMES["hex"]
    cfg = RunConfig(game="hex", rounds=0, games=N, train_id_levels=(args.level,), ood_levels=spec.ood_levels,
                    workers=args.workers, prices=BILLING[args.model], billing=BILLING[args.model])
    if args.dry:
        factory = first_legal_factory(name="scripted")
    else:
        factory = ModelSpec(args.model, key=load_key("OPENROUTER_API_KEY"), effort="medium", thinking_display="summarized")
    ledger = Ledger(BILLING[args.model], out / "ledger.jsonl", billing=BILLING[args.model], cap=args.cap)
    rows = []
    try:
        for t in args.checkpoints:
            inv = out / "inventories" / f"checkpoint_{t:03d}"
            if args.source == "empty":
                inventory = empty_inventory(inv)
            else:
                shutil.copytree(ROOT / "runs" / args.source / "inventories" / f"checkpoint_{t:03d}", inv)
                inventory = inv
            jobs = _jobs(spec.banks(N, "fresh", t), t, out, cfg)
            assert all(j.opponent_level == args.level for j in jobs)
            played = _play_checkpoint(factory(), factory, jobs, inventory, out, t, ledger, cfg)
            res = [r for r, _, _ in played["id"]]
            rows.append({"t": t, "points": sum(r.score for r in res), "games": len(res),
                         "unfinished": sum(r.end_reason != "finished" for r in res)})
            print(f"checkpoint {t}: {rows[-1]}, billed so far ${ledger.billed():.2f}", flush=True)
            (out / "probe.json").write_text(json.dumps({"billed": ledger.billed(), "rows": rows}, indent=1))
    except BudgetExceeded as exc:
        print(f"stopped: {exc}")
    (out / "probe.json").write_text(json.dumps({"billed": ledger.billed(), "rows": rows}, indent=1))
    print(json.dumps({"billed": round(ledger.billed(), 3), "rows": rows}))


if __name__ == "__main__":
    main()

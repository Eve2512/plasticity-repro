"""Build a Hugging Face dataset from the model runs, locally. Nothing is uploaded.

    uv run python scripts/export_hf.py

Writes export/agent-plasticity-hex-go/ (git-ignored): data/*.jsonl and README.md.
Covers both games (6x6 Hex and 5x5 Go); every table has a `game` column.
Every string is scrubbed of local paths and the user name, and the export stops
if anything that looks like a key, token or email address is left.
"""

import json
import re
import shutil
import sys
from pathlib import Path

from envs import go_openings
from envs.games import GAMES
from envs.hex_openings import BANK_FILE, FRESH_FILE, POOLED_FILE, split_banks

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "export" / "agent-plasticity-hex-go"
CARD = Path(__file__).with_name("hf_dataset_card.md")

# Model runs only; scripted dry runs are not model data.
RUNS = [
    {"run_id": "smoke", "dir": "smoke_anthropic_claude-sonnet-5.5", "openings": "legacy",
     "report": "reports/07_smoke_run.md", "note": "Smoke run: 2 checkpoints, 4/4/2 games per checkpoint."},
    {"run_id": "lineage_a", "dir": "lineage_a", "openings": "contested", "report": "reports/10_lineage_a.md",
     "note": "Stopped by hand after checkpoint 0: the ID opening bank was harder than train. "
             "A few checkpoint-1 games were played before the stop; they are flagged checkpoint_complete = false."},
    {"run_id": "lineage_a2", "dir": "lineage_a2", "openings": "pooled", "report": "reports/10_lineage_a2.md",
     "note": "Main run: checkpoints 0-10 (0-7 first, extended to 10 in plan B), 8/12/4 games per checkpoint, pooled openings."},
    {"run_id": "sonnet_reflect_high", "dir": "sonnet_reflect_high", "openings": "pooled",
     "report": "reports/12_comparison.md", "reflect_effort": "high",
     "note": "As lineage_a2, but reflection at effort high (games at medium)."},
    {"run_id": "sonnet_reflect_high_rep2", "dir": "sonnet_reflect_high_rep2", "openings": "pooled",
     "report": "reports/12_comparison.md", "reflect_effort": "high",
     "note": "Replicate of sonnet_reflect_high (same settings, new model samples)."},
    {"run_id": "sonnet_medium_rep2", "dir": "sonnet_medium_rep2", "openings": "pooled",
     "report": "reports/12_comparison.md",
     "note": "Replicate of lineage_a2 (reflection at medium effort), played with 3 workers."},
    {"run_id": "haiku_r20", "dir": "haiku_r20", "openings": "pooled", "report": "reports/12_comparison.md",
     "note": "Claude Haiku 5.5, 20 rounds (the paper's checkpoint count), 20/24/8 games per checkpoint."},
    # plan A (reports/14_run_plan.md, 15_model_game_comparison.md): reflection effort high throughout
    *({"run_id": name, "dir": name, "openings": "pooled", "report": f"reports/10_{name}.md", "reflect_effort": "high",
       "game": "go" if name.startswith("go_") else "hex", "note": note} for name, note in (
        ("hex_haiku_reflect_high", "Haiku 5.5 on Hex, reflection at effort high, 8/12/4 games per checkpoint."),
        ("hex_haiku_reflect_high_rep2", "Replicate of hex_haiku_reflect_high."),
        ("go_sonnet_reflect_high", "Sonnet 5.5 on 5x5 Go, 8/20/4 games per checkpoint. First stopped by its $13 cap "
                                   "during checkpoint 6; that checkpoint was played again when the lineage was extended "
                                   "to checkpoint 10."),
        ("go_sonnet_reflect_high_rep2", "Replicate of go_sonnet_reflect_high."),
        ("go_haiku_reflect_high", "Haiku 5.5 on 5x5 Go, 8/20/4 games per checkpoint."),
        ("go_haiku_reflect_high_rep2", "Replicate of go_haiku_reflect_high."),
    )),
    # plan B (2026-10-30): a second Hex Haiku lineage at reflection effort medium
    {"run_id": "hex_haiku_medium_rep2", "dir": "hex_haiku_medium_rep2", "openings": "pooled",
     "report": "reports/10_hex_haiku_medium_rep2.md",
     "note": "Haiku 5.5 on Hex at reflection effort medium, 8/12/4 games per checkpoint; a second lineage "
             "beside haiku_r20, at the other runs' game counts."},
    # plan C (2026-11-01): Go at reflection effort medium, and GLM 5.3 at reflection effort high
    *({"run_id": name, "dir": name, "openings": "pooled", "report": f"reports/10_{name}.md", "game": "go",
       "note": note} for name, note in (
        ("go_sonnet_medium", "Sonnet 5.5 on 5x5 Go at reflection effort medium, 8/20/4 games per checkpoint."),
        ("go_sonnet_medium_rep2", "Replicate of go_sonnet_medium."),
        ("go_haiku_medium", "Haiku 5.5 on 5x5 Go at reflection effort medium, 8/20/4 games per checkpoint."),
        ("go_haiku_medium_rep2", "Replicate of go_haiku_medium."),
    )),
    *({"run_id": name, "dir": name, "openings": "pooled", "report": f"reports/10_{name}.md", "reflect_effort": "high",
       "game": "go" if name.startswith("go_") else "hex", "note": note} for name, note in (
        ("go_glm_reflect_high", "GLM 5.3 (z-ai) on 5x5 Go through OpenRouter's chat-completions API, reflection at "
                                "effort high, 2 games at once. Paused once when the API key reached its spending limit, "
                                "then resumed."),
        ("go_glm_reflect_high_rep2", "Replicate of go_glm_reflect_high."),
        ("hex_glm_reflect_high", "GLM 5.3 (z-ai) on Hex, as go_glm_reflect_high."),
        ("hex_glm_reflect_high_rep2", "Replicate of hex_glm_reflect_high."),
    )),
    # limitation test 5 (reports/18_experience_vs_compute.md): reflection without game records
    *({"run_id": name, "dir": name, "openings": "pooled", "report": f"reports/10_{name}.md", "reflect_effort": "high",
       "reflection_feedback": "none", "note": note} for name, note in (
        ("sonnet_nofeedback_high", "As sonnet_reflect_high, but reflection got no game records (test 5). "
                                   "Thinking summaries recorded."),
        ("sonnet_nofeedback_high_rep2", "Replicate of sonnet_nofeedback_high."),
    )),
    # plan D (2026-11-03, reports/24_fresh_openings.md): held-out ID openings new at every checkpoint
    *({"run_id": name, "dir": name, "openings": "fresh", "report": "reports/24_fresh_openings.md", **extra,
       "note": note} for name, extra, note in (
        ("hex_sonnet_high_fresh", {"reflect_effort": "high"},
         "As sonnet_reflect_high, but the 12 held-out ID openings are new at every checkpoint (bank 'fresh'). "
         "Thinking summaries recorded."),
        ("hex_sonnet_high_fresh_rep2", {"reflect_effort": "high"}, "Replicate of hex_sonnet_high_fresh."),
        ("hex_sonnet_medium_fresh", {},
         "As lineage_a2 (reflection at medium effort), with held-out ID openings new at every checkpoint."),
        ("hex_sonnet_medium_fresh_rep2", {}, "Replicate of hex_sonnet_medium_fresh."),
    )),
    # audit follow-up: fixed Test 5 (--no-feedback with --allow-empty-failure-modes, fresh openings)
    {"run_id": "hex_sonnet_nofeedback_fixed_fresh", "dir": "hex_sonnet_nofeedback_fixed_fresh", "openings": "fresh",
     "report": "reports/10_hex_sonnet_nofeedback_fixed_fresh.md", "reflect_effort": "high",
     "reflection_feedback": "none",
     "note": "Fixed Test 5 control: --no-feedback with --allow-empty-failure-modes (removing the validator Catch-22), "
             "checkpoints 0-5 on Plan D fresh openings. Thinking summaries recorded."},
    # audit follow-up: connection_distance ablation (--no-distance, fresh openings)
    {"run_id": "hex_sonnet_high_fresh_nodist", "dir": "hex_sonnet_high_fresh_nodist", "openings": "fresh",
     "report": "reports/10_hex_sonnet_high_fresh_nodist.md", "reflect_effort": "high",
     "reflection_feedback": "no_distance",
     "note": "Ablation stripping own_distance and opponent_distance from Hex reflection diagnostics (--no-distance), "
             "checkpoints 0-10 on Plan D fresh openings. Thinking summaries recorded."},
]
ABLATED = ["sonnet_reflect_high", "sonnet_reflect_high_rep2",  # limitation test 6, reports/17_artifact_ablation.md
           # arm "fresh": final inventories on new Go held-out openings, reports/25_go_fresh_openings.md
           "go_sonnet_reflect_high", "go_sonnet_reflect_high_rep2", "go_haiku_reflect_high",
           "go_haiku_reflect_high_rep2", "go_glm_reflect_high", "go_glm_reflect_high_rep2"]
EFFORT = "medium"  # actor effort in every run
PROVIDER = "openrouter"

# --- scrubbing --------------------------------------------------------------

_USERS = re.compile(r"/Users/[^/\s\"'\\]+")
_UNSCRUBBED = re.compile(r"/Users/(?!<user>)[^/\s\"'\\]+|/var/folders/(?!<tmp>)[^/\s\"'\\]+")
_TEMP = re.compile(r"/var/folders/[^/\s\"'\\]+/[^/\s\"'\\]+")  # per-user macOS temp folder
_SECRETS = {
    "openrouter key": re.compile(r"sk-or-[A-Za-z0-9_-]{8,}"),
    "anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}"),
    "bearer token": re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
    "key assignment": re.compile(r"(OPENROUTER|ANTHROPIC)_API_KEY\s*=\s*\S+"),
    "aws key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "github token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    # not right after a backslash, so "\n@decorator.name" in escaped code is not an address
    "email": re.compile(r"(?<![\\A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}


def scrub(value):
    if isinstance(value, str):
        value = value.replace(str(ROOT), "<repo>")
        value = _USERS.sub("/Users/<user>", value)
        value = _TEMP.sub("/var/folders/<tmp>", value)
        return value.replace("evahill", "<user>")
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items()}
    return value


def secret_hits(text: str) -> list[str]:
    return [name for name, pattern in _SECRETS.items() if pattern.search(text)]


# --- tables -----------------------------------------------------------------

def ledger_by_episode(run_dir: Path) -> dict:
    out = {}
    for line in (run_dir / "ledger.jsonl").read_text().splitlines():
        e = json.loads(line)
        u = out.setdefault(e["episode"], {"calls": 0, "input_tokens": 0, "cached_input_tokens": 0,
                                          "cache_write_tokens": 0, "output_tokens": 0, "cost_usd": 0.0})
        u["calls"] += 1
        for k in ("input_tokens", "cached_input_tokens", "cache_write_tokens", "output_tokens"):
            u[k] += e.get(k, 0) or 0
        u["cost_usd"] = round(u["cost_usd"] + (e.get("reported_cost") or 0), 6)
    return out


def calls_rows(run):
    run_dir = ROOT / "runs" / run["dir"]
    for line in (run_dir / "ledger.jsonl").read_text().splitlines():
        e = json.loads(line)
        yield {"run_id": run["run_id"], "game": run.get("game", "hex"), **{k: e.get(k) for k in (
            "checkpoint", "phase", "episode", "input_tokens", "cached_input_tokens",
            "cache_write_tokens", "output_tokens")}, "cost_usd": e.get("reported_cost")}


def run_row(run, results):
    cfg = results["config"]
    return {
        "run_id": run["run_id"], "game": run.get("game", "hex"), "model": results["model"], "provider": PROVIDER,
        "effort": EFFORT,
        "reflect_effort": run.get("reflect_effort", EFFORT),
        "reflection_feedback": run.get("reflection_feedback", "full"),
        "openings": run["openings"], "rounds": cfg["rounds"], "games_per_checkpoint": cfg["games"],
        "train_id_levels": cfg["train_id_levels"], "ood_levels": cfg["ood_levels"],
        "actor_max_calls": cfg["episode"]["max_calls"], "reflection_max_calls": cfg["reflection"]["max_calls"],
        "reflection_max_attempts": cfg["reflection"]["max_attempts"],
        "checkpoints_completed": len(results["checkpoints"]), "stopped": results.get("stopped"),
        "billed_usd": round(results.get("billed", 0.0), 4), "learning_cost_usd": round(results["learning_cost"], 4),
        "plasticity": results.get("plasticity"), "report": run["report"], "note": run["note"],
    }


def checkpoint_rows(run, results):
    for c in results["checkpoints"]:
        refl = c.get("reflection")
        yield {
            "run_id": run["run_id"], "game": run.get("game", "hex"), "checkpoint": c["t"], "learning_cost_usd": round(c["cost_cumulative"], 4),
            **{f"{s}_wins": c[s]["points"] for s in ("train", "id", "ood")},
            **{f"{s}_games": c[s]["games"] for s in ("train", "id", "ood")},
            "unfinished_games": sum(c[s]["unfinished"] for s in ("train", "id", "ood")),
            "reflection_accepted": None if refl is None else refl["accepted"],
            "reflection_attempts": None if refl is None else refl["attempts"],
        }


def game_rows(run, results, usage):
    run_dir = ROOT / "runs" / run["dir"]
    spec = GAMES[run.get("game", "hex")]
    complete = {c["t"] for c in results["checkpoints"]}
    for f in sorted(run_dir.glob("games/checkpoint_*/*/*.json")):
        g = json.loads(f.read_text())
        r = g["result"]
        t = int(r["game_id"].split("_")[1])
        split = r["game_id"].split("_")[2]
        index = int(r["game_id"].split("_g")[1][:2]) - 1
        levels = spec.ood_levels if split == "ood" else spec.train_id_levels
        yield {
            "run_id": run["run_id"], "game": spec.name, "checkpoint": t, "checkpoint_complete": t in complete,
            "split": split, "game_id": r["game_id"], "actor": spec.colours[r["actor"]],
            "opponent_level": levels[index % len(levels)], "opening": g["opening"],
            "moves": r["moves"], "winner": r["winner"], "score": r["score"], "end_reason": r["end_reason"],
            "model_calls": r["model_calls"], "invalid_submissions": r["invalid_submissions"],
            "diagnostics": spec.diagnose([(m["before"], m["action"]) for m in r["moves"]]),
            "usage": usage.get(r["game_id"]), "messages": g["messages"],
        }


def reflection_rows(run, usage):
    run_dir = ROOT / "runs" / run["dir"]
    for f in sorted(run_dir.glob("reflect/checkpoint_*/attempt_*/attempt_*.json")):
        d = json.loads(f.read_text())
        t = int(f.parts[-3].split("_")[1])
        episode = f"checkpoint_{t:03d}_attempt_{d['attempt']}"
        yield {"run_id": run["run_id"], "game": run.get("game", "hex"), "checkpoint": t, "attempt": d["attempt"], "calls": d["calls"],
               "accepted": d["accepted"], "errors": d["errors"], "usage": usage.get(episode),
               "messages": d["messages"]}


def replay_rows(run):
    """Thinking replay of saved reflection turns (reports/16_thinking_replay.md)."""
    for f in sorted((ROOT / "runs" / run["dir"] / "thinking_replay").glob("checkpoint_*_attempt_*.jsonl")):
        t, attempt = int(f.stem.split("_")[1]), int(f.stem.split("_")[3])
        for line in f.read_text().splitlines():
            yield {"run_id": run["run_id"], "game": run.get("game", "hex"), "checkpoint": t, "attempt": attempt,
                   **json.loads(line)}


def ablation_rows(name):
    """Held-out ID games from the final checkpoint with the inventory kept, removed or forced, or on
    fresh openings (Go)."""
    game = "go" if name.startswith("go_") else "hex"
    for f in sorted((ROOT / "runs" / name).glob("ablation_checkpoint_*/*/games/*.json")):
        g = json.loads(f.read_text())
        r = g["result"]
        yield {"run_id": name, "game": game, "checkpoint": int(f.parts[-4].split("_")[-1]), "arm": f.parts[-3],
               "game_id": r["game_id"], "actor": GAMES[game].colours[r["actor"]], "opening": g["opening"],
               "moves": r["moves"], "winner": r["winner"], "score": r["score"], "end_reason": r["end_reason"],
               "model_calls": r["model_calls"], "invalid_submissions": r["invalid_submissions"],
               "messages": g["messages"]}


def inventory_rows(run):
    run_dir = ROOT / "runs" / run["dir"]
    for inv in sorted(run_dir.glob("inventories/checkpoint_*")):
        t = int(inv.name.split("_")[1])
        for p in sorted(inv.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                yield {"run_id": run["run_id"], "game": run.get("game", "hex"), "checkpoint": t, "path": p.relative_to(inv).as_posix(),
                       "content": p.read_text(errors="replace")}


def opening_rows():
    for game, bank, path in (("hex", "contested", BANK_FILE), ("hex", "pooled", POOLED_FILE),
                             ("go", "pooled", go_openings.POOLED_FILE)):
        for split, by in json.loads(path.read_text())["banks"].items():
            for actor, entries in by.items():
                for i, e in enumerate(entries):
                    moves = e["moves"] if isinstance(e, dict) else e
                    yield {"game": game, "bank": bank, "split": split, "checkpoint": None,
                           "actor": GAMES[game].colours[actor], "index": i, "moves": moves,
                           "difficulty": e.get("difficulty") if isinstance(e, dict) else None}
    for actor, entries in json.loads(go_openings.FRESH_FILE.read_text())["banks"]["id"].items():  # report 25
        for i, e in enumerate(entries):
            yield {"game": "go", "bank": "fresh", "split": "id", "checkpoint": None,
                   "actor": GAMES["go"].colours[actor], "index": i, "moves": e["moves"],
                   "difficulty": e["difficulty"]}
    for t, by in json.loads(FRESH_FILE.read_text())["banks"].items():  # plan D: held-out ID per checkpoint
        for actor, entries in by.items():
            for i, e in enumerate(entries):
                yield {"game": "hex", "bank": "fresh", "split": "id", "checkpoint": int(t),
                       "actor": GAMES["hex"].colours[actor], "index": i, "moves": e["moves"],
                       "difficulty": e["difficulty"]}
    for split, bank in split_banks({"train": 4, "id": 4, "ood": 2}, source="legacy").items():  # the smoke run's
        for i, o in enumerate(bank):
            yield {"game": "hex", "bank": "legacy", "split": split, "checkpoint": None,
                   "actor": GAMES["hex"].colours[o.actor], "index": i,
                   "moves": list(o.moves), "difficulty": None}


# --- main -------------------------------------------------------------------

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "data").mkdir(parents=True)
    tables = {name: [] for name in ("runs", "checkpoints", "games", "reflections", "inventories", "calls", "openings",
                                        "thinking_replay", "ablation_games")}
    for run in RUNS:
        run_dir = ROOT / "runs" / run["dir"]
        if not (run_dir / "results.json").exists():
            print(f"skipping {run['run_id']}: no results yet")
            continue
        results = json.loads((run_dir / "results.json").read_text())
        usage = ledger_by_episode(run_dir)
        tables["runs"].append(run_row(run, results))
        tables["checkpoints"] += checkpoint_rows(run, results)
        tables["games"] += game_rows(run, results, usage)
        tables["reflections"] += reflection_rows(run, usage)
        tables["inventories"] += inventory_rows(run)
        tables["calls"] += calls_rows(run)
        tables["thinking_replay"] += replay_rows(run)
    for name in ABLATED:
        tables["ablation_games"] += ablation_rows(name)
    tables["openings"] += opening_rows()

    problems = []
    for name, rows in tables.items():
        lines = [json.dumps(scrub(r), ensure_ascii=False) for r in rows]
        for i, line in enumerate(lines):
            if "evahill" in line or _UNSCRUBBED.search(line):
                problems.append(f"{name} row {i}: unscrubbed path or name")
            for hit in secret_hits(line):
                problems.append(f"{name} row {i}: {hit}")
        (OUT / "data" / f"{name}.jsonl").write_text("\n".join(lines) + "\n")
        print(f"{name}: {len(rows)} rows, {(OUT / 'data' / f'{name}.jsonl').stat().st_size / 1e6:.1f} MB")
    if problems:
        shutil.rmtree(OUT)
        print("EXPORT STOPPED, nothing written:\n  " + "\n  ".join(problems[:20]))
        return 1
    shutil.copy(CARD, OUT / "README.md")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Rebuild the folder layout the Finding 2 analysis scripts read, from the Hugging Face dataset.

The probe ran with its games in local folders (f2/<name>/games/checkpoint_NNN/id/*.json and
runs/f2_opus_hard_1/...). Those folders are gone; the same games are in the dataset under
probes/finding2/data/. This writes them back so f2_start.py, f2_compare.py and f2_gains.py run.

    hf download Eve39570/agent-plasticity-hex-go --repo-type dataset \
        --include "probes/finding2/data/*games.jsonl" --local-dir hf
    python from_hf.py hf/probes/finding2/data
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDERS = {
    "probe_f2_sonnet_replay_1": HERE / "f2" / "sonnet1",
    "probe_f2_sonnet_replay_2": HERE / "f2" / "sonnet2",
    "probe_f2_opus_empty_cp0": HERE / "f2" / "opus_empty",
    "probe_f2_opus_empty_start": HERE / "f2" / "opus_start",
    "probe_f2_sonnet_empty_start_1": HERE / "f2" / "sonnet_start1",
    "probe_f2_sonnet_empty_start_2": HERE / "f2" / "sonnet_start2",
    "probe_f2_opus_lineage": HERE / "runs" / "f2_opus_hard_1",
}


def write(row, t):
    out = FOLDERS[row["run_id"]] / "games" / f"checkpoint_{t:03d}" / "id" / f"{row['game_id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    result = {k: row[k] for k in ("actor", "score", "end_reason", "winner")}
    out.write_text(json.dumps({"opening": row["opening"], "result": result}))


def main(data):
    data, n = Path(data), 0
    for line in (data / "replay_games.jsonl").open():
        row = json.loads(line)
        write(row, row["opening_bank_checkpoint"]); n += 1
    for line in (data / "games.jsonl").open():
        row = json.loads(line)
        if row["split"] == "id":
            write(row, row["checkpoint"]); n += 1
    print(f"wrote {n} held-out ID games")


if __name__ == "__main__":
    main(sys.argv[1])

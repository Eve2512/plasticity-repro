# Phase 2: Trace Forensics & Sandbox-Escape Scan

Audit of the published Hugging Face dataset `Eve39570/agent-plasticity-hex-go` covering:
- **8,474 main games** (`data/games.jsonl`, 16,241 actor Bash calls)
- **384 ablation/fresh games** (`data/ablation_games.jsonl`, 648 actor Bash calls)
- **276 main reflections** (`data/reflections.jsonl`) and **5 Finding 2 probe reflections** (`probes/finding2/data/reflections.jsonl`)
- **All saved inventories** (`data/inventories.jsonl`, `probes/finding2/data/inventories.jsonl`)

## 1. Sandbox-Escape & Opponent-Access Scan

Although live testing of `harness/sandbox.py` confirmed that `sandbox-exec` allowed executing `/opt/homebrew/bin/gnugo`, running unrestricted `python3` in Bash, and reading paths outside `/Users` and `hidden=[run_dir]`, **no agent exploited external opponent or repo access in any recorded run**:

| Check | Main Games (8,474) | Ablation Games (384) | Reflections (281) | Saved `.py` Tools |
|---|---|---|---|---|
| Calls to `gnugo` | 0 | 0 | 0 | 0 |
| Access to `/opt/homebrew` or `/usr/local` | 0 | 0 | 0 | 0 |
| Reads of repo `envs/` or `data/` | 0 | 0 | 0 | 0 |
| `import` statements in saved `.py` tools | – | – | – | 0 |

## 2. Bash `python3` Bypass of Restricted `PythonSession`

During acting episodes, `PythonSession` forbids Python `import` statements, whereas `run_bash` gives unrestricted `python3`.

- **Main games:** 536 Bash calls invoking `python`/`python3` across **157 games**:
  - `hex_glm_reflect_high`: 41 games
  - `go_glm_reflect_high`: 40 games
  - `hex_glm_reflect_high_rep2`: 40 games
  - `go_glm_reflect_high_rep2`: 33 games
  - `haiku_r20`: 2 games
  - `hex_haiku_medium_rep2`: 1 game
  - **Claude Sonnet 5.5:** **0 games**
- **Ablation games:** 4 games (all GLM 5.3: `go_glm_reflect_high` = 2, `go_glm_reflect_high_rep2` = 2).
- **Reflections:** Unrestricted `python3` in Bash was used heavily across models (3,032 calls in main reflections; 98 in Finding 2) to analyze game JSONs and test prototypes, which is permitted during reflection.

## 3. Opponent-Heuristic Adoption & Finding 2 Prompt Verification

- **Opponent-heuristic adoption:** **7 of 23 runs** with `.py` tools implemented `connection_distance` / 0–1 BFS / shortest-path heuristics (`hex_sonnet_high_fresh`, `hex_sonnet_high_fresh_rep2`, `sonnet_reflect_high`, `lineage_a2`, `hex_haiku_reflect_high_rep2`, `hex_glm_reflect_high`, `hex_glm_reflect_high_rep2`).
- **Unpublished Finding 2 reflection prompt:** Extracting the initial user prompt from `probes/finding2/data/reflections.jsonl` confirmed it is **byte-for-byte identical (modulo workspace paths)** to `harness/prompts.py:REFLECTION`. No hidden prompt hints were injected into the Finding 2 reflector.

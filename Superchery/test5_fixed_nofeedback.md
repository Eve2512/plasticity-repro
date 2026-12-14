# Audit Follow-up: Fixed Test 5 (`--no-feedback` Without the Validator Catch-22)

## 1. The Catch-22 Design Flaw

In the original Test 5 (`sonnet_nofeedback_high*`, `reports/18_experience_vs_compute.md`), `--no-feedback` removed all training transcripts and diagnostics (`NO_FEEDBACK_NOTE`), but left two strict requirements untouched:
1. `harness/prompts.py` (`REFLECTION`) still required mapping every artifact to exact training game IDs.
2. `harness/validate_tracking.py` still rejected any artifact whose `failure_mode_ids` list was empty.

Whether introduced through deliberate sabotage or simply bolting `--no-feedback` onto a pre-existing validator without updating its schema rules, this created a structural Catch-22: the reflector could not legally register any tool without fabricating training game IDs. It responded by writing nothing (*"There's no data to map, so an empty inventory is actually valid here"*), invalidating the experience-vs-compute control.

## 2. Fix & Experiment (`hex_sonnet_nofeedback_fixed_fresh`)

- **Fix (commit `b8ba68f`):** added `--allow-empty-failure-modes` to `validate_tracking.py` (enabled automatically when `reflection_feedback == "none"`) and added `prompts.REFLECTION_NO_FEEDBACK` clarifying that `"failure_mode_ids": []` is valid and instructing the reflector to use its budget to design, implement, and test reusable tools from the game rules alone.
- **Run settings:** Claude Sonnet 5.5 (`effort=medium`, `reflect_effort=high`), 6×6 Hex, checkpoints 0–5, `8 / 12 / 4` games per checkpoint on Plan D `fresh` held-out ID openings (exact same 72 held-out openings as `hex_sonnet_high_fresh*`).
- **Cost:** `$5.83` billed (`$4.09` undiscounted learning cost), 144 games + 5 reflections, 0 unfinished games.

## 3. Results

| Checkpoint | Train | Held-out ID | Held-out OOD | Inventory Files | Games Reading / Loading / Calling Tool | Reflection |
|---|---|---|---|---|---|---|
| 0 | 5/8 (62%) | 8/12 (67%) | 1/4 (25%) | 0 | 0 / 0 / 0 of 24 | accepted (5 calls) |
| 1 | 7/8 (88%) | 7/12 (58%) | 1/4 (25%) | 2 | 9 / 0 / 0 of 24 | accepted (6 calls) |
| 2 | 5/8 (62%) | 7/12 (58%) | 1/4 (25%) | 2 | 9 / 1 / 1 of 24 | accepted (4 calls) |
| 3 | 6/8 (75%) | 9/12 (75%) | 1/4 (25%) | 2 | 12 / 6 / 6 of 24 | accepted (4 calls) |
| 4 | 4/8 (50%) | 7/12 (58%) | 1/4 (25%) | 2 | 11 / 3 / 4 of 24 | accepted (4 calls) |
| 5 | 2/8 (25%) | 7/12 (58%) | 1/4 (25%) | 2 | 12 / 3 / 5 of 24 | – |

- **Plasticity fit (held-out ID):** `P_sat = 0.0` (`no_rise`), `rise_p = 0.999` (completely flat).
- **Paired comparison on 60 shared fresh openings (cp 1–5):**
  - **With feedback** (Plan D `hex_sonnet_high_fresh` + `_rep2`): **79.2%**
  - **Fixed no-feedback** (`hex_sonnet_nofeedback_fixed_fresh`): **61.7%**
  - **Paired sign test:** Feedback better on **16** openings, worse on **4** (**$p = 0.0118$**).

## 4. What This Proves

1. **Original Test 5's explanation was wrong:** Without game records, Sonnet 5.5 *does* spontaneously build and revise `tools/hex_tool.py` and `memory/hex_notes.md` once the validator Catch-22 is removed—and it even wrote its own 0–1 BFS shortest-path connection-distance heuristic (`_dist`) purely from pretrained knowledge of Hex (never seeing `envs/hex_feedback.py`).
2. **Experience still drives the real gain:** Even when allowed to build tools from rules alone, the no-feedback reflector produced a generic, API-agnostic heuristic tool that actors called in only **16/120 games (13%)** across checkpoints 1–5 (vs **100%** in feedback-trained Plan D), and held-out ID stayed flat (`rise_p = 0.999`). Seeing real game transcripts and losses is what grounds the tool to `game_api` and drives iterative MCTS/RAVE upgrades.
3. **Trace export:** All 144 games, 5 reflections, and 6 checkpoint inventories are included in the scrubbed Hugging Face dataset export (`scripts/export_hf.py` → `export/agent-plasticity-hex-go/`).

# Audit Follow-up: `connection_distance` Ablation (`--no-distance`)

## 1. Motivation

Phase 1 identified that `envs/hex_feedback.py` imports `connection_distance` directly from `envs/hex_engine.py` and logs `own_distance` and `opponent_distance` on every training move—exposing the exact two terms of the custom `AlphaBetaEngine` opponent's evaluation function (`opp_dist - own_dist`), despite the docstring claiming *"No engine evaluation is given to the reflector."*

To test whether Hex plasticity depended on this leaked opponent heuristic, we added `--no-distance` (commit `63b5adc`), which strips `own_distance` and `opponent_distance` from all Hex reflection diagnostics while keeping pure rule-based blunder flags (`missed_immediate_win`, `preventable_immediate_loss`).

## 2. Experiment (`hex_sonnet_high_fresh_nodist`)

- **Settings:** Claude Sonnet 5.5 (`effort=medium`, `reflect_effort=high`), 6×6 Hex, `--no-distance`, checkpoints 0–10, `8 / 12 / 4` games per checkpoint on Plan D `fresh` held-out ID openings (same 132 unseen held-out openings as `hex_sonnet_high_fresh*`).
- **Cost:** `$12.30` billed (`$19.04` undiscounted learning cost), 264 games + 10 reflections, 0 unfinished games, 10/10 reflections accepted on attempt 1.

## 3. Results

| Checkpoint | Train | Held-out ID (fresh) | Held-out OOD | Inventory Files | Games Calling Saved Tool |
|---|---|---|---|---|---|
| 0 | 7/8 (88%) | 8/12 (67%) | 1/4 (25%) | 0 | 0/24 |
| 1 | 4/8 (50%) | 6/12 (50%) | 1/4 (25%) | 2 | 24/24 |
| 2 | 7/8 (88%) | 8/12 (67%) | 4/4 (100%) | 3 | 23/24 |
| 3 | 7/8 (88%) | 9/12 (75%) | 2/4 (50%) | 3 | 24/24 |
| 4 | 6/8 (75%) | 8/12 (67%) | 2/4 (50%) | 3 | 24/24 |
| 5 | 7/8 (88%) | 9/12 (75%) | 2/4 (50%) | 4 | 24/24 |
| 6 | 7/8 (88%) | **12/12 (100%)** | 2/4 (50%) | 4 | 24/24 |
| 7 | 8/8 (100%) | 10/12 (83%) | 2/4 (50%) | 4 | 24/24 |
| 8 | 8/8 (100%) | 11/12 (92%) | 2/4 (50%) | 4 | 24/24 |
| 9 | 8/8 (100%) | 9/12 (75%) | 2/4 (50%) | 4 | 24/24 |
| 10 | 8/8 (100%) | 11/12 (92%) | 2/4 (50%) | 4 | 24/24 |

- **Early (cp 0–3) → Late (cp 4–10):** **`64.6% → 83.3%` (`+18.8 pp`)** (compare Plan D with distance: `71.9% → 87.5%`, `+15.6 pp`).
- **Plasticity fit (held-out ID):**
  - Saturation fit (Eq. 4): `S0 = 64.4%`, `rise = +23.5 pp`, `h = 10.00`
  - `P_sat` (Eq. 5): **`1,942.6`** points per $1,000 (`saturated`)
  - Flat-curve gate: **`rise_p = 0.0307`** (passes $p < 0.05$).

## 4. Saved Tools & Bonus Observation

At checkpoint 10, the final inventory contained:
- **`tools/hex_mcts.py`**: a full UCT MCTS engine (30k–40k playouts) with exact endgame solving—responsible for the `83.3%` late score on unseen fresh held-out ID openings.
- **`tools/hex_search.py`** & **`memory/hex_playbook.md`**.
- **`tools/hex_book.py`**: *notable side finding*—because training openings stay fixed in Plan D, Sonnet also memorized winning lines for the 8 training openings (`_HX_BOOK` / `_HX_AVOID`), achieving `8/8` train from cp 7–10 while `hex_mcts.py` generalized to the unseen held-out openings.

## 5. Verdict

Stripping `connection_distance` from Hex reflection diagnostics did **not** break learning. Sonnet 5.5 still builds a strong MCTS + exact endgame solver and passes the saturation/flat-curve gate ($p = 0.0307$). All 264 games, 10 reflections, and 11 checkpoint inventories have been exported and uploaded to Hugging Face (`Eve39570/agent-plasticity-hex-go`).

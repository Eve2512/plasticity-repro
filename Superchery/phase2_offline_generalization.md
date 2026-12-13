# Phase 2: Offline Opponent-Generalization Stress Test

To test whether the learned Hex tools genuinely generalize—or instead overfit to the repo's deterministic `AlphaBetaEngine` and its leaked `connection_distance` heuristic—we extracted the final saved `.py` tools from `inventories.jsonl` and evaluated them offline (zero API calls).

## 1. Saved Tool Code Inspection

| Lineage (Final Checkpoint) | File | Algorithm Implemented | Uses `connection_distance` / BFS? | Hardcoded Opening Book? |
|---|---|---|---|---|
| `hex_sonnet_high_fresh` (cp 10) | `tools/hex_search.py` (285 lines) | MCTS + exact endgame solver (`exact_solve`) | Yes (`two_dist`) | No |
| `hex_sonnet_high_fresh_rep2` (cp 10) | `tools/hex_mcts.py` (252 lines) | UCT MCTS + tactical checks | Yes (`distance`) | No |
| `sonnet_reflect_high` (cp 10) | `tools/hex_mcts.py` (267 lines) | RAVE-MCTS + exact endgame solver | Yes (`_hx_dist`) | No |
| `sonnet_reflect_high_rep2` (cp 10) | `tools/hex_search.py` (359 lines) | Alpha-beta + MCTS + exact solver | Yes (`dist`) | No |
| `probe_f2_opus_lineage` (cp 5) | `tools/hex_engine.py` (790 lines) | Bitboard + electrical resistance + exact solver | Yes (`dist_layers`) | Yes (`book_move`) |

## 2. Offline Match Results (Plan D Final Tools)

Both Plan D high-effort Sonnet final tools were evaluated at a fixed budget of **3,000 playouts/move** across 24 fresh held-out openings (12 from `cp 0` [mean difficulty `2.333`] and 12 from `cp 10` [mean difficulty `2.667`]) against three opponents:
1. **`AB_10k_det`**: the repo's deterministic `AlphaBetaEngine(10_000)`.
2. **`AB_10k_rand`**: `AlphaBetaEngine(10_000)` with randomized move ordering (breaks deterministic tie-breaking).
3. **`MCTS_300`**: an independent pure-Python UCT MCTS opponent with random playouts and **zero `connection_distance` heuristic**.

| Saved Tool (3k playouts) | Opponent | cp 0 (12 openings) | cp 10 (12 openings) | Total (24) |
|---|---|---|---|---|
| `hex_sonnet_high_fresh` | `AB_10k_det` (repo) | 7/12 (58.3%) | 7/12 (58.3%) | 14/24 (58.3%) |
| `hex_sonnet_high_fresh` | `AB_10k_rand` (jitter) | 7/12 (58.3%) | 6/12 (50.0%) | 13/24 (54.2%) |
| `hex_sonnet_high_fresh` | `MCTS_300` (no heuristic) | 12/12 (100.0%) | 11/12 (91.7%) | **23/24 (95.8%)** |
| `hex_sonnet_high_fresh_rep2` | `AB_10k_det` (repo) | 8/12 (66.7%) | 9/12 (75.0%) | 17/24 (70.8%) |
| `hex_sonnet_high_fresh_rep2` | `AB_10k_rand` (jitter) | 9/12 (75.0%) | 9/12 (75.0%) | 18/24 (75.0%) |
| `hex_sonnet_high_fresh_rep2` | `MCTS_300` (no heuristic) | 12/12 (100.0%) | 11/12 (91.7%) | **23/24 (95.8%)** |

## 3. Verdict

- **No collapse under non-determinism:** Randomizing the opponent's move ordering did not degrade either tool (`54.2%` vs `58.3%`, and `75.0%` vs `70.8%`).
- **Strong transfer to a non-`connection_distance` opponent:** Both tools scored **23/24 (95.8%)** against an independent UCT MCTS opponent.
- **Conclusion:** Despite `connection_distance` leaking in `envs/hex_feedback.py`, the learned Plan D Hex tools are genuine general search engines rather than deterministic-opponent exploits.

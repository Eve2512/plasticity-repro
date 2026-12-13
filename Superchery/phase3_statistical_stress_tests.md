# Phase 3: Statistical & Methodological Stress Tests ($0)

Executed directly against the 528 Plan D held-out ID games and checkpoint ledgers in `runs/` (zero API calls).

## 1. Difficulty-Adjusted Plan D Re-analysis

Phase 1 found a monotonic difficulty drift in `data/hex_openings_fresh_id.json` (`mean=2.333` at cp 0–4 rising to `2.667` at cp 10, where higher = easier). To isolate true learning from difficulty drift, we re-evaluated Plan D early (`0–3`) vs late (`4–10`) within each difficulty stratum (`d=1, 2, 3`), weighted by the fixed cp 0–3 distribution (`3/12`, `2/12`, `7/12`), and ran 50,000 difficulty-stratified permutations (shuffling early/late labels only within each difficulty stratum):

| Condition | Raw Early → Late | Difficulty-Adjusted Early → Late | Stratified Perm $p$ | Share of Raw Gain from Drift |
|---|---|---|---|---|
| **Sonnet High (fresh)** | `71.9% → 87.5%` (`+15.6 pp`) | **`71.9% → 86.7%` (`+14.9 pp`)** | **`0.0179`** | **4.9%** |
| **Sonnet Medium (fresh)** | `57.3% → 56.0%` (`-1.3 pp`) | `57.3% → 56.3%` (`-1.0 pp`) | `0.890` | – |

Within-stratum breakdown for **Sonnet High (fresh)**:
- `diff=1`: `83.3% → 86.7%` (`+3.3 pp`, 12 vs 15 openings)
- `diff=2`: `68.8% → 65.4%` (`-3.4 pp`, 8 vs 13 openings)
- `diff=3`: `67.9% → 92.9%` (`+25.0 pp`, 28 vs 56 openings)

**Continuous logistic regression (`score ~ checkpoint + I(d==2) + I(d==3)`):**
- High pooled: $\beta_{\text{cp}} = +0.266$ ($\text{SE}=0.060$, $p = 8.26 \times 10^{-6}$); $\beta_{d3} = -0.296$ ($p = 0.52$)
- `hex_sonnet_high_fresh` alone: $\beta_{\text{cp}} = +0.245$ ($\text{SE}=0.087$, $p = 0.0051$)
- `hex_sonnet_high_fresh_rep2` alone: $\beta_{\text{cp}} = +0.286$ ($\text{SE}=0.082$, $p = 0.00050$)
- Medium pooled: $\beta_{\text{cp}} = +0.044$ ($\text{SE}=0.040$, $p = 0.27$)

**Verdict:** The `pool[t::checkpoints]` difficulty drift is a real code bug, but it explains **only 4.9%** of the high-effort learning gain. Both high-effort lineages exhibit strong, statistically significant learning curves after controlling for opening difficulty.

---

## 2. Checkpoint-Split Sensitivity (Plan D High, Openings as Unit)

Testing every early/late cutoff from `0–1` through `0–5` (20,000 permutations each) shows zero split cherry-picking—`0–3 → 4–10` was the most conservative window:

| Split Window | Raw Gain (perm $p$) | Difficulty-Adjusted Gain (stratified perm $p$) |
|---|---|---|
| `cp 0–1 → 2–10` | `+26.2 pp` ($p = 0.00175$) | `+25.8 pp` ($p = 0.00155$) |
| `cp 0–2 → 3–10` | `+20.8 pp` ($p = 0.00305$) | `+20.2 pp` ($p = 0.00240$) |
| `cp 0–3 → 4–10` | `+15.6 pp` ($p = 0.01415$) | `+14.9 pp` ($p = 0.01750$) |
| `cp 0–4 → 5–10` | `+17.1 pp` ($p = 0.00625$) | `+16.0 pp` ($p = 0.00815$) |
| `cp 0–5 → 6–10` | `+18.1 pp` ($p = 0.00360$) | `+17.2 pp` ($p = 0.00495$) |

---

## 3. GLM 5.3 `P_sat` Without Checkpoint-0 Forfeits

Re-fitting Eq. 4–5 from checkpoint 1 onward (dropping checkpoint 0, where GLM forfeited most games to call/time limits) collapses GLM's `P_sat` significance across all 4 lineages:

| Lineage | `cp 0..10` `P_sat` (`rise_p`) | `cp 1..10` `P_sat` (`rise_p`) |
|---|---|---|
| `hex_glm_reflect_high` | `5,806.9` (`p = 0.031`) | `6,701.2` extrapolated (`p = 0.061`) |
| `hex_glm_reflect_high_rep2` | `24,657.5` (`p = 0.32`) | `0.0` no_rise (`p = 0.94`) |
| `go_glm_reflect_high` | `48,432.4` (`p = 0.020`) | `0.0` no_rise (`p = 1.00`) |
| `go_glm_reflect_high_rep2` | `59,959.4` (`p = 0.0081`) | `6,788.1` extrapolated (`p = 0.96`) |

---

## 4. Step-Down Holm–Bonferroni Check (10 Headline Claims)

| Rank | Claim | Raw $p$ | Holm-Adjusted $p$ | Step-Down Result |
|---|---|---|---|---|
| 1 | Plan D High vs Medium (late, sign test) | `1e-08` | `1e-07` | PASS |
| 2 | Go final Sonnet vs GLM (40 fresh) | `1.5e-06` | `1.35e-05` | PASS |
| 3 | Hex late Sonnet vs GLM (fixed) | `0.00098` | `0.00784` | PASS |
| 4 | Go final Haiku vs GLM (40 fresh) | `0.0015` | `0.0105` | PASS |
| 5 | Finding 2: Sonnet rise vs 1M (probe) | `0.002` | `0.012` | PASS |
| 6 | Finding 2: Opus > Sonnet at cp 0 | `0.004` | `0.020` | PASS |
| 7 | Hex late Sonnet vs Haiku (fixed) | `0.012` | `0.048` | PASS |
| 8 | Plan D High early → late (raw perm) | `0.015` | `0.045` | PASS |
| 9 | Test 5: Feedback vs no-feedback (sign) | `0.039` | `0.078` | **FAIL** |
| 10 | Finding 2: Gap shrinks (two-sided) | `0.048` | `0.048` *(blocked at rank 9)* | **FAIL** |

**Takeaway:** Finding 1 on Hex (Sonnet high-effort learning vs medium/Haiku) is statistically robust across difficulty adjustment, split cutoffs, and multiple-testing correction. The two weakest claims—**Test 5 (Experience vs Compute)** and **Finding 2 (Opus vs Sonnet gap shrinkage)**—are the exact targets for follow-up experiments.

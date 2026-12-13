# Phase 2: Report Reconciliation & Go Symmetry-Leakage Impact

## 1. Report-to-Raw-Data Reconciliation (`checkpoints.jsonl` vs `FINDINGS.md`)

All 8 headline early → late held-out ID rows in `README.md` and `FINDINGS.md` were recomputed directly from raw `id_wins` and `id_games` in Hugging Face `data/checkpoints.jsonl`:

| Condition | Split Window | Recomputed from HF Raw | Reported in `FINDINGS.md` | Match? |
|---|---|---|---|---|
| Hex Sonnet high (fresh) | cp 0–3 → 4–10 | `71.9% → 87.5%` | `72% → 88%` | Exact |
| Hex Sonnet medium (fresh) | cp 0–3 → 4–10 | `57.3% → 56.0%` | `57% → 56%` | Exact |
| Hex Sonnet high (fixed) | cp 0–3 → 4–10 | `72.9% → 83.3%` | `73% → 83%` | Exact |
| Hex Sonnet medium (fixed) | cp 0–3 → 4–10 | `59.4% → 65.5%` | `59% → 65%` | Exact |
| Hex Haiku high (fixed) | cp 0–2 → 3–10 | `44.4% → 40.1%` | `44% → 40%` | Exact |
| Go Sonnet high (fixed) | cp 0–2 → 3–10 | `56.7% → 59.7%` | `57% → 60%` | Exact |
| Go Sonnet medium (fixed) | cp 0–2 → 3–10 | `60.0% → 61.2%` | `60% → 61%` | Exact |
| Go Haiku high (fixed) | cp 0–2 → 3–10 | `55.0% → 46.9%` | `55% → 47%` | Exact |

**Verdict:** 8/8 exact matches. No evidence of hand-edited or fabricated summary numbers.

---

## 2. Go Fresh-Opening Symmetry-Leakage Impact (`ablation_games.jsonl`)

Phase 1 found that **10 of the 40** openings in `data/go_openings_fresh_id.json` (25%) are 8-fold dihedral-symmetry duplicates of `train` openings in `data/go_openings_pooled.json`. We re-scored all 240 Go fresh ablation games (`arm == "fresh"`) after separating the 30 truly unseen openings from the 10 symmetry-leaked ones:

| Lineage | All 40 Openings | Clean 30 Openings | Symmetry-Leaked 10 Openings |
|---|---|---|---|
| `go_sonnet_reflect_high_rep2` | 95.0% | **96.7%** | 90.0% |
| `go_sonnet_reflect_high` | 50.0% | **53.3%** | 40.0% |
| `go_haiku_reflect_high` | 67.5% | **70.0%** | 60.0% |
| `go_haiku_reflect_high_rep2` | 57.5% | **56.7%** | 60.0% |
| `go_glm_reflect_high_rep2` | 52.5% | **53.3%** | 50.0% |
| `go_glm_reflect_high` | 17.5% | **23.3%** | 0.0% |

**Verdict:** Five of six lineages scored *higher* on the 30 clean openings than on the 10 leaked ones. The dihedral-symmetry bug is a real data-hygiene flaw in `envs/go_openings.py`, but it did **not** inflate Go held-out scores or distort the Go model ranking.

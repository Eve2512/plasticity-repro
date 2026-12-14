# 10 Lineage `hex_sonnet_high_fresh_nodist`: anthropic/claude-sonnet-5.5 on 6x6 Hex

Checkpoints 0–10; games per checkpoint {'train': 8, 'id': 12, 'ood': 4}; openings: fresh.
Hex reflection diagnostics stripped `own_distance` and `opponent_distance` (`--no-distance` ablation).
Billed $12.30 (cap $13.00); learning cost priced the paper's way $19.04.

| Checkpoint | Learning cost so far | Train | Held-out ID | Held-out OOD | Unfinished | Inventory files | Games reading / loading / calling saved artifacts | Reflection |
|---|---|---|---|---|---|---|---|---|
| 0 | $0.00 | 88 % | 67 % | 25 % | 0 | 0 | 0 / 0 / 0 of 24 | accepted (1) |
| 1 | $1.04 | 50 % | 50 % | 25 % | 0 | 2 | 22 / 24 / 24 of 24 | accepted (1) |
| 2 | $2.91 | 88 % | 67 % | 100 % | 0 | 3 | 5 / 24 / 23 of 24 | accepted (1) |
| 3 | $4.90 | 88 % | 75 % | 50 % | 0 | 3 | 24 / 24 / 24 of 24 | accepted (1) |
| 4 | $6.90 | 75 % | 67 % | 50 % | 0 | 3 | 24 / 24 / 24 of 24 | accepted (1) |
| 5 | $9.32 | 88 % | 75 % | 50 % | 0 | 4 | 4 / 24 / 24 of 24 | accepted (1) |
| 6 | $11.25 | 88 % | 100 % | 50 % | 0 | 4 | 7 / 24 / 24 of 24 | accepted (1) |
| 7 | $13.08 | 100 % | 83 % | 50 % | 0 | 4 | 11 / 24 / 24 of 24 | accepted (1) |
| 8 | $14.58 | 100 % | 92 % | 50 % | 0 | 4 | 11 / 24 / 24 of 24 | accepted (1) |
| 9 | $16.08 | 100 % | 75 % | 50 % | 0 | 4 | 8 / 24 / 24 of 24 | accepted (1) |
| 10 | $17.67 | 100 % | 92 % | 50 % | 0 | 4 | 8 / 24 / 24 of 24 | – |

## Plasticity (held-out ID)

- Average plasticity (Eq. 3, last checkpoint): 1414.6 points per $1,000.
- Saturation fit (Eq. 4): S0 = 64.4 %, rise = 23.5 points, h = 10.00.
- P_sat (Eq. 5, paper rules): 1942.6 points per $1,000 (saturated).
- Rise against a flat curve: p = 0.0307; it passes the p < 0.05 gate from report 03.

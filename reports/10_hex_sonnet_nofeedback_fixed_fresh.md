# 10 Lineage `hex_sonnet_nofeedback_fixed_fresh`: anthropic/claude-sonnet-5.5 on 6x6 Hex

Checkpoints 0–5; games per checkpoint {'train': 8, 'id': 12, 'ood': 4}; openings: fresh.
Reflection saw no game records (limitation test 5: experience vs compute).
Billed $5.83 (cap $9.00); learning cost priced the paper's way $4.09.

| Checkpoint | Learning cost so far | Train | Held-out ID | Held-out OOD | Unfinished | Inventory files | Games reading / loading / calling saved artifacts | Reflection |
|---|---|---|---|---|---|---|---|---|
| 0 | $0.00 | 62 % | 67 % | 25 % | 0 | 0 | 0 / 0 / 0 of 24 | accepted (1) |
| 1 | $0.58 | 88 % | 58 % | 25 % | 0 | 2 | 9 / 0 / 0 of 24 | accepted (1) |
| 2 | $1.33 | 62 % | 58 % | 25 % | 0 | 2 | 9 / 1 / 1 of 24 | accepted (1) |
| 3 | $1.94 | 75 % | 75 % | 25 % | 0 | 2 | 12 / 6 / 6 of 24 | accepted (1) |
| 4 | $2.66 | 50 % | 58 % | 25 % | 0 | 2 | 11 / 3 / 4 of 24 | accepted (1) |
| 5 | $3.41 | 25 % | 58 % | 25 % | 0 | 2 | 12 / 3 / 5 of 24 | – |

## Plasticity (held-out ID)

- Average plasticity (Eq. 3, last checkpoint): -2440.7 points per $1,000.
- Saturation fit (Eq. 4): S0 = 61.5 %, rise = 1.9 points, h = 10.00.
- P_sat (Eq. 5, paper rules): 0.0 points per $1,000 (no_rise).
- Rise against a flat curve: p = 0.999; it does not pass the p < 0.05 gate from report 03.

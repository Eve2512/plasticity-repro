# Finding 2 probe

Code for the Finding 2 probe in [FINDINGS.md](../../FINDINGS.md) (section 9): does the model that
starts higher also gain more? Held-out ID games are played against the 1M-node alpha-beta engine
(the OOD level) on the plan D fresh openings. $45.39 in all. Games and traces are on the Hugging
Face dataset under `probes/finding2/`.

These scripts were rebuilt from the session log that wrote them (the original folder was
cleared). The only changes from what ran are the repo path (`ROOT`), the docstrings, and two
new files: `from_hf.py` and `f2_gains.py` (the gain and gap tests, which ran inline).

#### run

The paid steps, as they ran (OpenRouter key in `.env`; `--dry` plays a scripted model instead):

```
$ .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-sonnet-5.5 --source hex_sonnet_high_fresh --checkpoints 0 1 2 3 4 5 --out sonnet1 --cap 4 --yes
$ .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-sonnet-5.5 --source hex_sonnet_high_fresh_rep2 --checkpoints 0 1 2 3 4 5 --out sonnet2 --cap 4 --yes
$ .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-opus-5.5 --source empty --checkpoints 0 --out opus_empty --cap 3.5 --yes
$ .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-opus-5.5 --source empty --checkpoints 6 7 8 9 --out opus_start --cap 19 --yes
$ .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-sonnet-5.5 --source empty --checkpoints 6 7 8 9 --out sonnet_start1 --cap 2.5 --yes
$ .venv/bin/python probes/finding2/f2_replay.py --model anthropic/claude-sonnet-5.5 --source empty --checkpoints 6 7 8 9 --out sonnet_start2 --cap 2.5 --yes
$ .venv/bin/python probes/finding2/f2_lineage.py --game hex --model anthropic/claude-opus-5.5 --effort medium \
    --reflect-effort high --rounds 5 --openings fresh --train 8 --id 12 --ood 1 --workers 4 --cap 30 \
    --name f2_opus_hard_1 --yes
```

The analysis needs no API. Get the games from the dataset, then:

```
$ hf download Eve39570/agent-plasticity-hex-go --repo-type dataset --include "probes/finding2/data/*games.jsonl" --local-dir probes/finding2/hf
$ .venv/bin/python probes/finding2/from_hf.py probes/finding2/hf/probes/finding2/data
wrote 336 held-out ID games
$ .venv/bin/python probes/finding2/f2_start.py
Sonnet 38 %, Opus 62 %
Opus better/worse on 20/5 openings, sign p 0.0041, perm p 0.00021
$ .venv/bin/python probes/finding2/f2_compare.py
End (cp 3-5): Opus 69 %, Sonnet 67 %; Sonnet better/worse 5/8 of 36, sign p 0.58, perm p 0.87
$ .venv/bin/python probes/finding2/f2_gains.py
Opus-Sonnet gap start 24 end 3 shrink 21 one-sided perm p 0.023779762202377975
Opus start 62 end 69 two-sided perm p 0.5112148878511215
Sonnet start 38 end 67 two-sided perm p 0.0022899771002289977
```

`probe_finding2.py` is the earlier check on the main runs (GLM's P_sat); it reads `runs/` and
`export/`.

#### notes

- One Opus lineage. The start test pairs 60 openings; the end test pairs 36.
- The rises and the gap test compare different openings (60 at the start, 36 at the end), so
  they are unpaired permutation tests, and the gap test is one-sided.
- Openings are the unit; the two Sonnet lineages are averaged per opening, so lineage-level
  variation is not in the p-values.

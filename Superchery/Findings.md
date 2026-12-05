After recent allegations that anthropic was sabotaging ML research, I thought that surely this project would not be affected as it was a simple reproduction of a really interesting paper, oh how wrong I was. It seems that fable 5.2 and Opus 5.5 despite being at the "forefront" of the frontier of intelligence have secretly left critical vulnerabilities along with sandbox security flaws which undermine the quality of the results and research. So I've had to employ the unsung hero of this saga, neon, to get to the bottom of this and actually see if this reproduction holds up. 

Back in October after reading this paper on agent plasticity, and seeing that agents could self improve through reusing experience artifacts, I was interested in reproducing it. For context they studied self-improvement in a controlled setting where agents amortize past experience into reusable artifacts that are inherited by future instances and measured performance on training at specific checkpoints and held-out environment interactions while accounting for learning cost. The whole crux of this paper is that they introduce agent plasticity, the efficiency with which an agent converts experience into gains in future held-out performance. 

Anyways my main goal was to reproduce the 2 main findings which were:
- self-improvement depends on model and task; transfer to stronger opponents is not uniform
- the best performer is not always the most plastic

A more detailed breakdown of the findings is under FINDINGS.md, but this reproduction would differ from the paper in a few ways, because a more faithful reproduction would have cost $3000+ minimum, hence the ~10x scaled down reproduction. In the best case scenario, seeing that the findings could still hold despite a very scaled down reproduction would have been very exciting. 

Now the first difference was that only 6×6 Hex and 5×5 Go games would be played (no Chess hard or NetHack), 3 models would be tested for plasticity (consisting of one open model GLM 5.3 and 2 closed anthropic models, at different thinking levels each) as opposed to the papers 6 models tested (all closed models from OpenAI, Anthropic & Gemini 3.1 Pro), and there would be 11 checkpoints as opposed the paper's 20, with fewer games per checkpoint. For the game opponents, a pure-Python alpha-beta engine at 3k–100k nodes per move (train and ID) and 1M (OOD) were used, scaled down from the paper's 10k–1M and 10M. Also the game openings were 4/5-ply instead of the paper's 10/11-ply (except for the smoke tests), and were filtered so that a weak player loses and a 30k-node engine wins (to actually measure skill rather than it being trivially easy), and for lineage_a2 the openings were dealt to the splits by engine-scored difficulty.* In total 8,474 games were played, 276 reflections were collected and saved alongside the inventories which are on Hugging face.

Though the biggest limitation was that paper shared no code. Now with hindsight, its fair to see that the fact that this had been successfully reproduced on such a small scale was quite suspicious, but in all fairness I spent a solid a few weeks on this after work and even though I read through all the code, iterated, made probes into different approaches that could be tested (which not all were published), perhaps it was my emotional and time investment that made me blissfully ignorant. What im saying is that put on paper and heavily summarised it was far from a simple and straight forward reproduction, but more of a a drawn out back and forth process of testing, and a shit ton of credits spent. 

Anyways enough of the context, below is a more detailed breakdown on the undercover sabotage

So I had neon run an audit on the validity & stress test the results, as well as run trace forensics on the HF dataset**. I had neon audit for prompt & grader leakage, checking for any added hints or weird wording between condition, integrity of the opening banks, checking if there's no difficulty drift across checkpoints (making sure the late checkpoints aren't systematically easier than the earlier ones), and other small things. as for the trace forensics, scanned for possible sandbox cheating & escape,

now sabotage section

Considering I spent $350+ in credits and only >$2worth of credits in neon to find all the flaws, Is mildly infuriating to say the least but it is what it is. 


>>not on anthropic hiding reasoning traces to prevent "misuse" as if they are not doing it, oh the irony.


* the other more minor differences are listed in the dataset card here https://huggingface.co/datasets/Eve39570/agent-plasticity-hex-go
  
** the dataset contains traces form the models that were tested, because some of the models tested were from anthropic only a summary of thinking was accessible, making the auditing more obscure.



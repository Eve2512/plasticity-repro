After recent allegations that anthropic was sabotaging ML research, I thought that surely this project would not be affected as it was a simple reproduction of a really interesting paper, oh how wrong I was. It seems that fable 5.2 and Opus 5.5 despite being at the "forefront" of the frontier of intelligence have secretly left critical vulnerabilities along with sandbox security flaws which undermine the quality of the results and research. So Ive had to employ the unsung hero of this saga, neon, to get to the bottom of this and actually see if this reproduction holds up. 

(Give a quick break down on the repro I was doing to give context on what was sabotaged and why it undermines the results I had initially set out to do) 
Back in October after reading this paper on agent plasticity, and seeing that agents could self improve through reusing experience artifacts, I was interested in reproducing it. For context they studied self-improvement in a controlled setting where agents amortize past experience into reusable artifacts that are inherited by future instances and measured performance on training at specific checkpoints and held-out environment interactions while accounting for learning cost. The whole crux of this paper is that they introduce agent plasticity, the efficiency with which an agent converts experience into gains in future held-out performance. 

Anyways my main goal was to reproduce the 2 main findings which were:
- self-improvement depends on model and task; transfer to stronger opponents is not uniform
- the best performer is not the most plastic

a more detailed breakdown of the findings is under FINDINGS.md

and my major limitation was, paper shared no code, different games were played in the paper but bc of budgetary limitations not all were done, different number of checkpoints, not same number of models. Now with hindsight its fair to see that this had been successfully reproduced on such a small scale was quite suspicious, but in all fairness I spent a solid few days on this after work and even though I read through all the code, made iterations, probes into different methods (not all were published), perhaps it was my emotional and time investment that made me ignore this. what im saying is that put on paper and heavily summarised this was not a simple and straight forward reproduction, but drawn out back and forth process of testing, and a shit ton of credits spent.  

Anyways enough of the context, below is a more detailed breakdown on the sabotage

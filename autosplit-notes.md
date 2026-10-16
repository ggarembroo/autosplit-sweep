Speed-aware tensor split sweep on heterogeneous RPC nodes

Setup
- two ggml-rpc-server instances on loopback, compute budgets 12 threads and 1 thread
- llama-bench build b10743, model Qwen2.5-0.5B Q4_K_M, 24 layers
- tests pp256 and tg256, repeated runs, raw llama-bench csv in the same session folder

Method
- per-node baselines measured first, full model on one node
- tensor split swept from 90/10 down to 10/90, layer granularity of a 24 layer model is about 4 pct
- balance point s* = t_slow / (t_fast + t_slow)

Results
- tg baselines 21.89 ms and 37.90 ms per token, balance 63.4 pct of layers to the fast node
- pp baselines 3.80 ms and 13.29 ms per token, balance 77.8 pct of layers to the fast node
- any split is slower than the fastest single node for single stream generation
- above the balance point prompt processing beats the additive chain model, stages partially overlap

Session variance note
- absolute times drift between measurement sessions up to 2x due to rpc-server busy-poll contention on the same machine
- reproduced across independent sessions, 60/50 splits were the best splits (27.3 and 27.5 ms) while some sessions degraded high fast shares (45 to 47 ms)
- the direction of the result is stable, treat single point values as indicative

Files
- autosplit-sweep.png  the chart
- autosplit-sweep-results.csv  the table behind the chart

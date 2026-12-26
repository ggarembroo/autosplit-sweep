# autosplit-sweep

A small measurement sweep of **speed-aware tensor split (`-ts`) on two
heterogeneous `ggml-rpc` nodes over loopback**. It measures prompt processing
(`pp`) and token generation (`tg`) with `llama-bench` while shifting layers
between a fast and a slow node, looks for the balance point predicted by a
simple additive model, and compares it with reality.

This repository is a **research draft**: raw per-run logs, scripts, one summary
table, one chart and notes. It is not a serving stack and makes no claim beyond
the single machine/model/build measured below.

## What was measured

From [`autosplit-notes.md`](autosplit-notes.md):

- **Setup:** two `ggml-rpc-server` instances on loopback on one Windows machine —
  fast node `127.0.0.1:50052` (`12` threads), slow node `127.0.0.1:50053`
  (`1` thread).
- **Tooling:** `llama-bench` from llama.cpp build **b10743** (Windows,
  `C:\kruko\prism-win`), model **Qwen2.5-0.5B-Instruct-Q4_K_M** (24 layers),
  `-ngl 99`.
- **Sweep:** tensor split from `90/10` down to `10/90`, tests `pp256` and
  `tg256`, repeated runs. Layer granularity of a 24-layer model is about 4%.
- **Baselines:** each node first runs the full model alone.

## Results (summary)

| Metric | Fast node (100%) | Slow node (0%) | Additive balance `s* = t_slow / (t_fast + t_slow)` |
|---|---:|---:|---:|
| `tg` (ms per token) | 21.89 | 37.90 | **63.4%** of layers on the fast node |
| `pp` (ms per token) | 3.80 | 13.29 | **77.8%** of layers on the fast node |

- For single-stream generation (`tg`), **any split is slower than the fastest
  single node** — the sweep quantifies the balance point, it does not produce a
  tg speedup.
- For prompt processing (`pp`), at shares above the balance point the measured
  time is **below the additive chain model** (`s * t_fast + (1 - s) * t_slow`):
  the two stages partially overlap.
- **Session variance is large:** absolute times drift up to 2x between
  measurement sessions because the two busy-polling `rpc-server` instances
  contend on the same machine. 60/50 splits were the best splits in the
  measured sessions (27.3 and 27.5 ms), while some sessions degraded high
  fast-node shares (45–47 ms). The **direction** of the result is stable; treat
  single-point values as indicative, not exact.

## Repository contents

| File | What it is |
|---|---|
| [`autosplit-sweep-results.csv`](autosplit-sweep-results.csv) | Summary table behind the chart (see format below). |
| [`autosplit-sweep.png`](autosplit-sweep.png) | Chart: `tg` and `pp` ms/token vs fast-node share, with additive model line, balance point and error bars. |
| [`autosplit-notes.md`](autosplit-notes.md) | Original raw notes: setup, method, result numbers, session variance note. |
| `autosplit-chart.py` | Renders the PNG and writes `results.csv`/`balance.txt` from raw `run_*.csv` files (uses Pillow). |
| `parse_final.py` | Aggregates raw `run_s3*`/`run_r2*` CSVs into `summary_final.json` (sweep3 tg + sweep2 pp dataset). |
| `compare_finalize.py` | Cross-session comparison and canonical dataset from `sweep4` (fresh single session); writes `summary_final.json`. |
| `sweep.ps1`, `sweep2.ps1`, `sweep3.ps1`, `sweep4.ps1` | PowerShell drivers that call `llama-bench.exe` per split point and save `run_<name>.csv` / `.err`. |
| `validate_results.py` | Stdlib validator for the committed CSV, notes, PNG, README, scripts and requirements. |
| `tests/test_repo.py` | Stdlib unit checks (CSV baselines, balance formula, files, license). |
| `ci/github-actions.yml` | CI workflow definition (see [CI](#ci) below). |
| `requirements.txt` | Only `Pillow` (bounded range) for the chart script. |

## CSV format

`autosplit-sweep-results.csv` has the header:

```text
metric,share_fast_pct,ms_per_token,sd_pct
```

- `metric`: `tg` (token generation) or `pp` (prompt processing).
- `share_fast_pct`: percentage of layers assigned to the fast node (`100` =
  fast node only, `0` = slow node only, splits `90/10`, `80/20`, `70/30`,
  `60/40`, `50/50`, `30/70`).
- `ms_per_token`: milliseconds per token (lower is better).
- `sd_pct`: run-to-run standard deviation, in percent of the mean.

There are 16 rows (8 points for each metric). The `tg` series comes from the
`sweep3` session plus `s3b` reruns for the 60/50 points; the `pp` series comes
from the `sweep2`/`r2` session (as stated in `autosplit-chart.py`).

The chart `autosplit-sweep.png` is a two-panel plot (tg on top, pp below):
measured curve with error bars, the additive chain-model line (`blue` fast-node
contribution + `orange` slow-node contribution, dashed `gray` sum), and a
vertical dashed line at the balance point. Labels are in Russian.

## How to run

Requirements: Windows with PowerShell, a llama.cpp build that has
`llama-bench.exe` and `ggml-rpc-server.exe`, the Qwen2.5-0.5B-Instruct Q4_K_M
GGUF, Python 3.10+ and `pip install -r requirements.txt` for the chart script.

**Paths are hardcoded** to the original machine (`C:\kruko\prism-win`,
`C:\kruko\gguf-backup\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf`,
`C:\kruko\autosplit-sweep`, Windows fonts in `C:\Windows\Fonts`). Edit the
constants at the top of the `sweep*.ps1` and Python scripts before running.

1. Start two RPC servers (or let `sweep4.ps1` do it):

   ```powershell
   .\ggml-rpc-server.exe -H 127.0.0.1 -p 50052 -t 12
   .\ggml-rpc-server.exe -H 127.0.0.1 -p 50053 -t 1
   ```

2. Run a sweep driver from the folder that contains `llama-bench.exe`:

   ```powershell
   .\sweep4.ps1   # fresh single-session pass: tg+pp, starts/stops rpc servers itself
   .\sweep2.ps1   # pp series  (-p 256 -n 64  -r 2)
   .\sweep3.ps1   # tg series  (-p 16  -n 256 -r 3)
   .\sweep.ps1    # initial wide sweep (includes 85/15, 75/25, ... and ub probes)
   ```

   Each point is a `llama-bench.exe -m <gguf> --rpc <nodes> -ngl 99 -p <P> -n <N>
   -r <R> -t 4 -o csv [-ts 90/10 ...]` run; stdout goes to `run_<name>.csv`,
   stderr to `run_<name>.err`.

3. Rebuild the summary/chart from the raw `run_*.csv` files:

   ```bash
   python parse_final.py       # or compare_finalize.py for the sweep4 canonical set
   python autosplit-chart.py   # needs Pillow; writes PNG + results.csv + balance.txt
   ```

4. Validate the committed artifacts (no GPU, no network, stdlib only):

   ```bash
   python validate_results.py
   python -m unittest discover -s tests -v
   ```

## What is not in the repository

- Raw `run_*.csv` / `.err` per-point logs and `summary_final.json`: the scripts
  read them from `C:\kruko\autosplit-sweep`, which is not committed. Only the
  summarized table in `autosplit-sweep-results.csv`, the rendered chart and the
  notes are published, so the post-processing scripts cannot regenerate the
  chart from a clean clone without re-running the sweeps on your own machine.
- A parameterized/portable driver: paths and ports are constants, not CLI
  flags.

## Limitations

- **Loopback only.** Both nodes are processes on one machine sharing the same
  CPU, memory and scheduler. The `rpc-server` busy-poll contention explains the
  up-to-2x drift between sessions. This says nothing about two real phones over
  Wi-Fi.
- **Draft / historical tooling.** Measured with llama-bench build **b10743**
  and an old RPC server. That build predates the `llama.cpp` CVE floor
  (`b8492`, CVE-2026-34159 and older RPC RCEs) used in the author's other
  projects; `ggml-rpc` has no authentication or encryption. Bind RPC servers to
  `127.0.0.1` only and never expose them to a network.
- **One model, one machine.** 36M–0.5B class model (Qwen2.5-0.5B, 24 layers,
  Q4_K_M); the ~4% layer granularity is specific to 24 layers. Results may
  differ for other models, quantizations, thread counts and hardware.
- **Single-stream only.** No batched/continuous-batching or multi-user claims;
  `tg` never beats the fastest single node in these measurements.
- **Research code quality.** Hardcoded Windows paths, Russian chart labels,
  Windows font lookup with fallback to Pillow's default font; not packaged as a
  library.

## CI

The workflow definition is in [`ci/github-actions.yml`](ci/github-actions.yml).
Move it to `.github/workflows/ci.yml` to activate GitHub Actions (the path
requires a token with `workflow` scope). It runs, on a clean checkout with
Python 3.12: `pip install -r requirements.txt`, `compileall`, `validate_results.py`
and the stdlib unit tests — no RPC servers, no sweeps, no model downloads.

## License

MIT. See [LICENSE](LICENSE).

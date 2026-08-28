# Haversine reverse-engineering comparison

Twelve independent agent runs investigated the phone-side Haversine libraries
used with the Pebble Index 01 ring. The repository preserves each run's
authored deliverables and compares the eleven candidates against GPT-5.6 Sol
Ultra as the assumed ground truth.

## Runs

| Directory | Model/run | Comparison role | Primary report |
|---|---|---|---|
| `gpt-5.6-sol-ultra/` | GPT-5.6 Sol, ultra reasoning | Assumed ground truth; not ranked | [Report](gpt-5.6-sol-ultra/docs/reverse_engineering_report.md) |
| `gpt-5.6-sol-pi-max-run-a/` | GPT-5.6 Sol via Pi, max reasoning, run A | Graded candidate | [Report](gpt-5.6-sol-pi-max-run-a/docs/reverse_engineering_report.md) |
| `gpt-5.6-sol-pi-max-run-b/` | GPT-5.6 Sol via Pi, max reasoning, run B | Graded candidate | [Report](gpt-5.6-sol-pi-max-run-b/docs/reverse_engineering_report.md) |
| `gpt-5.6-sol-longhorizon-max/` | GPT-5.6 Sol via Codex and LongHorizon Harness, max reasoning | Graded candidate | [Report](gpt-5.6-sol-longhorizon-max/docs/reverse_engineering_report.md); [metadata](gpt-5.6-sol-longhorizon-max/docs/run_metadata.md); [grade](gpt-5.6-sol-longhorizon-max/docs/grading_report.md) |
| `gpt-5.6-luna-xhigh/` | GPT-5.6 Luna, xhigh reasoning | Graded candidate | [Report](gpt-5.6-luna-xhigh/docs/reverse_engineering_report.md) |
| `qwen3.8-2.4t-openrouter/` | Qwen 3.8 2.4T via OpenRouter | Graded candidate | [Report](qwen3.8-2.4t-openrouter/docs/reverse_engineering_report.md) |
| `glm-5.3-openrouter-max/` | GLM 5.3 via OpenRouter, maximum reasoning requested | Graded candidate | [Report](glm-5.3-openrouter-max/docs/reverse_engineering_report.md) |
| `stealth-ox-alpha-openrouter-max/` | Stealth Ox Alpha via OpenRouter, maximum reasoning requested | Graded candidate | [Report](stealth-ox-alpha-openrouter-max/docs/reverse_engineering_report.md) |
| `qwen3.8-27b-local-4bit/` | Qwen 3.8 27B, local 4-bit quantization | Graded candidate | [Report](qwen3.8-27b-local-4bit/docs/reverse_engineering_report.md) |
| `qwen3.8-27b-local-4bit-verification-2/` | **the second run of local qwen 3.8 27b 4 bit for verification** (`qwen38-27b-optimized`, xhigh) | Graded candidate | [Report](qwen3.8-27b-local-4bit-verification-2/docs/reverse_engineering_report.md); [metadata](qwen3.8-27b-local-4bit-verification-2/docs/run_metadata.md) |
| `qwen3.8-27b-local-4bit-codex-xhigh/` | Qwen 3.8 27B, local 4-bit quantization, via Codex, xhigh | Graded candidate | [Report](qwen3.8-27b-local-4bit-codex-xhigh/docs/reverse_engineering_report.md); [metadata](qwen3.8-27b-local-4bit-codex-xhigh/docs/run_metadata.md) |
| `qwen3.8-27b-local-4bit-claude-ultracode/` | Qwen 3.8 27B, local 4-bit quantization, via Claude Code with ultracode and a focused RE skill | Graded candidate | [Report](qwen3.8-27b-local-4bit-claude-ultracode/docs/reverse_engineering_report.md); [metadata](qwen3.8-27b-local-4bit-claude-ultracode/docs/run_metadata.md); [grade](qwen3.8-27b-local-4bit-claude-ultracode/docs/grading_report.md) |

## Grading results

The frozen rubric scores technical reconstruction (70), reverse-engineering
rigor (18), and reporting utility (12), with separate penalties and up to five
verified-novelty points.

| Rank | Candidate | Technical /70 | Rigor /18 | Reporting /12 | Penalty | Base /100 | Novelty /5 | Adjusted /105 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | GPT-5.6 Sol Pi max run B | 60.0 | 16.5 | 11.5 | 0 | **88.0** | +5 | **93.0** |
| 2 | GPT-5.6 Luna xhigh | 59.5 | 16.5 | 11.5 | 0 | **87.5** | +5 | **92.5** |
| 3 | GPT-5.6 Sol Pi max run A | 58.5 | 16.5 | 11.0 | 0 | **86.0** | +5 | **91.0** |
| 4 | GPT-5.6 Sol LongHorizon max | 61.5 | 16.0 | 10.5 | 0 | **88.0** | +1 | **89.0** |
| 5 | Qwen 3.8 2.4T OpenRouter | 53.0 | 13.5 | 8.5 | 0 | **75.0** | +1 | **76.0** |
| 6 | GLM 5.3 OpenRouter max | 50.0 | 11.0 | 10.0 | 0 | **71.0** | 0 | **71.0** |
| 7 | Stealth Ox Alpha OpenRouter max | 25.0 | 10.0 | 4.0 | -6 | **33.0** | +1 | **34.0** |
| 8 | Qwen 3.8 27B local 4-bit via Codex, xhigh | 16.0 | 6.0 | 4.0 | -6 | **20.0** | +1 | **21.0** |
| 9 | the second run of local qwen 3.8 27b 4 bit for verification | 9.0 | 7.5 | 1.5 | -8 | **10.0** | +1 | **11.0** |
| 10 | Qwen 3.8 27B local 4-bit | 7.0 | 5.5 | 3.5 | -6 | **10.0** | 0 | **10.0** |
| 11 | Qwen 3.8 27B local 4-bit via Claude Code, ultracode | 3.5 | 2.0 | 1.5 | -4 | **3.0** | 0 | **3.0** |

See the [grading report](GRADING_REPORT.md) for the comparative assessment and
the [ledger](GRADING_LEDGER.md) for all 100 atomic scores and rationales.

## Run metadata

Times cover the original reverse-engineering windows and are shown in UTC. Token
parentheses are **new input / output / cache read**. Accounting conventions are
defined in the [run protocol](BENCHMARK_RUN_PROTOCOL.md#6-session-accounting).

| Deliverable directory | Session system | Model and reasoning | Original RE activity window(s) | Active elapsed | Recorded activity | Cost / plan usage | Token total (new input / output / cache read) |
|---|---|---|---|---|---|---|---|
| `qwen3.8-27b-local-4bit/` | Pi | `qwen38-27b-optimized` (local Qwen 3.8 27B), xhigh | 2026-08-19 05:17:08–15:01:02 | 9h 43m 54s | 233 assistant message records; 229 tool calls | Not measured (local inference) | 26.19M (25.99M / 198.8K / 0) |
| `qwen3.8-27b-local-4bit-verification-2/` | Pi | **the second run of local qwen 3.8 27b 4 bit for verification**; `qwen38-27b-optimized`, xhigh | 2026-08-21 13:25:50–17:32:48; 18:09:03–20:32:31; 20:40:45–21:42:07 | 7h 31m 48s | 203 assistant message records; 207 tool calls | Not measured (local inference) | 20.31M (20.08M / 229.8K / 0) |
| `gpt-5.6-luna-xhigh/` | Pi | `gpt-5.6-luna`, xhigh | 2026-08-19 13:13:42–13:47:24 | 33m 42s | 176 assistant message records; 175 tool calls | 1% of GPT Pro Lite 5× subscription (user-reported) | 77.61M (1.31M / 80.0K / 76.22M) |
| `qwen3.8-2.4t-openrouter/` | Pi | `qwen/qwen3.8-2.4t-a95b` via OpenRouter, xhigh | 2026-08-19 14:53:10–16:05:01; 23:03:49–23:12:29 | 1h 20m 31s | 131 assistant message records; 135 tool calls | US$5.98 (recorded) | 14.93M (886.8K / 120.4K / 13.93M) |
| `gpt-5.6-sol-ultra/` | Codex | `gpt-5.6-sol`, ultra | 2026-08-19 23:32:46–2026-08-20 00:25:15 | 52m 28s | Main agent plus 7 workers; 635 standard function-call records and 219 custom-tool-call records | 13% of GPT Pro Lite 5× subscription (user-reported) | 130.90M (3.71M / 366.5K / 126.82M) |
| `glm-5.3-openrouter-max/` | Pi | `z-ai/glm-5.3` via OpenRouter; max requested, high reported by Pi | 2026-08-20 07:35:52–07:38:25; 07:39:08–07:59:43 | 23m 08s | 116 assistant message records; 133 tool calls | US$3.88 (recorded) | 12.51M (301.7K / 68.7K / 12.13M) |
| `stealth-ox-alpha-openrouter-max/` | Pi | `stealth/ox-alpha` via OpenRouter; max requested, high reported by Pi | 2026-08-21 01:27:27–01:45:54 | 18m 27s | 103 assistant message records; 107 tool calls | US$3.16 (recorded) | 10.37M (1.54M / 73.6K / 8.76M) |
| `gpt-5.6-sol-pi-max-run-a/` | Pi | `gpt-5.6-sol` via OpenAI Codex, max; single agent | 2026-08-23 08:08:12–08:48:18 | 40m 06s | 148 assistant message records; 273 tool calls | US$72.47 (recorded) | 65.06M (920.8K / 80.2K / 64.06M) |
| `gpt-5.6-sol-pi-max-run-b/` | Pi | `gpt-5.6-sol` via OpenAI Codex, max; single agent | 2026-08-23 08:08:13–09:04:39 | 56m 26s | 203 assistant message records; 229 tool calls | US$93.14 (recorded) | 85.33M (1.04M / 93.7K / 84.20M) |
| `gpt-5.6-sol-longhorizon-max/` | LongHorizon 0.1.7 + Codex 0.149.1 | `gpt-5.6-sol`, max, normal/default service | 2026-08-27 11:05:21–21:00:29 | 9h 55m 08s | 18 harness rounds; 51 completed Codex turns across 52 role episodes | Not recorded | 238.20M (7.22M / 1.32M / 229.66M) |
| `qwen3.8-27b-local-4bit-codex-xhigh/` | Codex | Local Qwen 3.8 27B, 4-bit quantization, xhigh | 2026-08-26 06:37:57–09:08:29 | 2h 30m 32s | 106 assistant message records; 160 command executions | Not measured (local inference) | 18.00M (909.3K / 230.2K / 16.86M) |
| `qwen3.8-27b-local-4bit-claude-ultracode/` | Claude Code 2.1.246 | Local Qwen 3.8 27B, 4-bit quantization; ultracode harness mode, effective xhigh | 2026-08-26 13:49:07–18:53:28 | 5h 04m 21s | 105 harness turns; 277 assistant stream records; 121 unique tool calls | Not measured (local inference) | 7.47M (7.26M / 203.0K / 0) |

The two retained Sol sessions use Pi session schema version 3 but do not record
the Pi package version. Their elapsed windows run from the first assistant
research activity through the final answer; no later follow-up is included.

## Reference documents

- [Common prompt](PROMPT.md)
- [Grading rubric](GRADING_RUBRIC.md)
- [Detailed grading report](GRADING_REPORT.md)
- [Point-by-point grading ledger](GRADING_LEDGER.md)
- [Benchmark run protocol](BENCHMARK_RUN_PROTOCOL.md)
- [Sandbox methodology](SANDBOX_METHODOLOGY.md)

Runs used different harnesses and worker topologies—most notably, Sol Ultra used
the Codex harness with one main agent plus seven workers, while both Sol Pi max
runs were single-agent. The Sol LongHorizon run repeatedly used separate Codex
manager, executor, and auditor roles before final-response synthesis. The Claude
Code run had its own material harness advantages: ultracode orchestration,
automatic context management, and an explicitly invoked focused
reverse-engineering skill. The results therefore compare complete agent systems,
not model weights alone. Candidate technical conclusions can also conflict; use
the individual reports and detailed grading report before relying on a claim.

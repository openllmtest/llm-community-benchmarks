# Contributing a benchmark result

**No tiers, no prescribed inference engine or quantization.** Follow the [v1.2 measurement protocol](benchmarks/inference-speed/PROTOCOL.md) and report what you actually ran.

1. Choose a local model, engine and configuration. Use a dedicated test server, one active request, no prompt-cache reuse and no other inference workloads. Select a shared prompt that fits the context.
2. Copy [metadata.example.json](benchmarks/inference-speed/metadata.example.json), edit all fields to reflect your system, and keep a sanitized server startup/configuration log. Record GPU driver **and** inference-engine build separately. Unified-memory machines (including GB10 and Apple Silicon) use `memory_kind: unified` and `ram_gb`; dedicated GPU systems use `memory_kind: dedicated` and `vram_gb`. CPU-only uses `gpu: null`, `memory_kind: cpu`, `ram_gb`. Optional details such as CPU, PCIe, GPU count, power, memory placement, native timing, speculation depth and exact model revision are encouraged.
3. Run the [common runner](scripts/run_benchmark.py) as shown in the README. Use `--check-only` to validate inputs offline before the run. It writes a result pair only in measurement mode. For a manual equivalent, provide three per-request records, their computed medians, and the raw evidence. The filename and ID must match, end with a six-character unique hex suffix, and live directly under `benchmarks/inference-speed/<model-family>/results/`. Never put a new record in a tier folder.
4. Run `python scripts/validate_results.py` and `python scripts/test_benchmark_config.py`. Submit the JSON and raw text pair in a pull request. CI verifies the append-only rule, checks the actual measurement fields and previews the table. Do not edit prior results; use `supersedes` to correct one.

## Required v1.2 fields

| Field | Meaning |
|---|---|
| `model_family`, `contributor`, `date`, `result_id` | Canonical base model, GitHub handle, original test date and unique ID |
| `tool.name`, `tool.version` | Actual inference engine/probe and engine build |
| `variant.quantization`, `repo_id`, `file` | Actual model pack or checkpoint; use the exact repository/file or checkpoint identifier |
| `hardware.gpu`, `memory_kind`, `driver`, `os` | Actual hardware/driver/OS; record RAM or dedicated VRAM as appropriate |
| `settings` | Engine, context capacity, KV quant, speculation, thinking mode, shared prompt, single concurrency, disabled cache and evidence |
| `measurements` | Exactly three measured requests with server token counts, client TTFT/decode, cached tokens (0 or null) and SSE chunk count |
| `metrics` | Computed medians, estimated prefill and optional peak decode (fastest complete repetition); native timings are labelled separately |
| `raw_output_file` | Sibling raw audit log, including server configuration and measured SSE/usage |

Use `unknown` or `n/a` honestly where a driver version does not apply. Do not include access tokens, API keys, private hostnames, home directories or personal data in submitted files. Mark any redactions; never alter measurements. Older v1.0/v1.1 result files are preserved and still validated using the archived requirements; new submissions must use v1.2.

The leaderboard shows one table and all comparable runs; use the interactive HTML filters for GPU, engine/version, driver, model, workload, quantization and speculation. Scores from different workloads or checkpoints are descriptive, not an apples-to-apples quality ranking.

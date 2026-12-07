# Qwen4-35B-A3B (pinned test setup)

[Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B) is a mixture-of-experts (MoE) model with 256 routed experts, 8 selected per token, plus one shared expert. The GGUF contains 40 backbone blocks and one MTP block. The benchmark follows the four-tier design from [Qwen3.8](../qwen3.8-27b/README.md) with the same context windows, KV cache types, prompts and measurement procedure ([protocol v1.1](../PROTOCOL.md)). The model quantizations and MoE memory placement are adapted to Qwen4.

## Pinned recipe per VRAM tier

Source of all model files: [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF). Unsloth publishes the 2-bit and 4-bit variants as `UD-Q2_K_XL` and `UD-Q4_K_M`. Both shards of the selected quant are required; the second contains the Engram table. Keep them together in the same directory and pass the first shard to llama-server. T2 and T3 use the **same** downloaded files. No vision projector is required.

| Tier | VRAM | Quantization (download both shards) | Context | KV cache (K/V) | Prompt preset | CPU expert layers | Disk size |
|---|---:|---|---:|---|---|---:|---:|
| T1 - low-end | 16 GB | `UD-Q2_K_XL` ([1/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q2_K_XL/Qwen4-35B-A3B-UD-Q2_K_XL-00001-of-00002.gguf), [2/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q2_K_XL/Qwen4-35B-A3B-UD-Q2_K_XL-00002-of-00002.gguf)) | 64000 | q4_0 / q4_0 | [Prompt_35_000_tkn.txt](../test-data/Prompt_35_000_tkn.txt) | 8 | 27.7 GB |
| T2 - med-end | 24 GB | `UD-Q4_K_M` ([1/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf), [2/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00002-of-00002.gguf)) | 128000 | q4_0 / q4_0 | [Prompt_75_000_tkn.txt](../test-data/Prompt_75_000_tkn.txt) | 6 | 35.2 GB |
| T3 - high-end | 32 GB | `UD-Q4_K_M` ([1/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf), [2/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00002-of-00002.gguf)) | 240000 | q8_0 / q8_0 | [Prompt_120_000_tkn.txt](../test-data/Prompt_120_000_tkn.txt) | 0 | 35.2 GB |
| T4 - time-traveler | >32 GB | `Q8_0` ([1/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/Q8_0/Qwen4-35B-A3B-Q8_0-00001-of-00002.gguf), [2/2](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/Q8_0/Qwen4-35B-A3B-Q8_0-00002-of-00002.gguf)) | 262144 | f16 / f16 | [Prompt_120_000_tkn.txt](../test-data/Prompt_120_000_tkn.txt) | 0 | 60.0 GB |

T1/T2 use fixed partial CPU expert offload to leave memory for the pinned long contexts instead of shortening them. The first shards alone are about 15.05 GiB (T1) and 22.04 GiB (T2); 8 and 6 CPU expert layers respectively are initial, conservative fit settings, not yet hardware-verified. T3 and T4 keep all routed experts on the GPU. T4 is intended for rigs with sufficient VRAM (48 GB or more is recommended for Q8_0 and its large F16 KV cache); not every GPU above 32 GB will necessarily fit. If a recipe OOMs, report it so the community can adjust the config and this README together; do not silently change conditions for ranked runs.

### Common MoE and server settings

- Full GPU layer offload request: `-ngl 999` (all available layers; the MTP block is unused when MTP is off). `--n-cpu-moe` moves only the routed expert tensors of the first N layers to host memory, not entire transformer layers.
- Eight active routed experts: `--override-kv qwen4exp.expert_used_count=int:8`. This is also the model default.
- Qwen4's large n-gram embedding table (Engram) stays on the host with `--override-tensor '^per_layer_token_embd\.weight$=CPU' --load-mode mmap --lazy-mode on`. It is fetched on demand from the second shard, not an additional download. Storage speed, OS page cache and system RAM can affect results. See [Unsloth's Qwen4 guide](https://unsloth.ai/docs/models/qwen4).
- GPU expert cache disabled (`--moe-cache-mib 0`) and automatic fitting disabled (`--fit off`) so everyone runs the same placement.
- Flash Attention on (`-fa 1`), MTP off (`--spec-type none`), one stream (`--parallel 1`), and prompt caching off (`--no-cache-prompt`). MTP is deliberately off for Qwen4, as in the initial LM Studio baseline; Qwen3.8 remains MTP-on.

### Initial reference result

The original LM Studio configuration (Q4_K_M, 240000 context, q8_0 KV, 8 experts) reported about 98 tok/s at 120k prompt size. On an RTX 5090, standalone llama-server b13043 reported 116.0 streamed chunks/s median and 18.1 s median TTFT under historical protocol v1.0 using the **LM Studio Community** GGUF. This [result](results/unranked/2026-12-07-tensornom4d-qwen4-35b-a3b-aaf630.json) and [raw output](results/unranked/2026-12-07-tensornom4d-qwen4-35b-a3b-aaf630.raw.txt) are preserved as unranked because the final tier recipe uses Unsloth.

The pinned **Unsloth UD-Q4_K_M T3 recipe** was subsequently verified on the RTX 5090 with llama-server b13043: **106.4 streamed chunks/s median, 18.9 s median TTFT** under historical protocol v1.0 ([historical result](results/high-end/2026-12-07-tensornom4d-qwen4-35b-a3b-53af25.json), [raw output](results/high-end/2026-12-07-tensornom4d-qwen4-35b-a3b-53af25.raw.txt)). T1, T2 and T4 still await measured hardware runs. The v1.1 probe now counts actual completion tokens; these historical scores require fresh runs before they can be compared on the corrected leaderboard.

### Corrected protocol v1.1 results (RTX 5090)

Both runs used the same Unsloth UD-Q4_K_M GGUF, Q8_0 KV cache, eight routed experts and the same 120,496-token actual prompt, with three 400-token completions and no prompt cache.

| Configuration | Median decode | Median TTFT | Classification |
|---|---:|---:|---|
| 240k context, MTP off | 101.4 tok/s | 19.6 s | [T3 ranked](results/high-end/2026-12-07-tensornom4d-qwen4-35b-a3b-eca743.json) |
| 128k context, MTP on (2 drafts) | 135.3 tok/s | 20.1 s | [Unranked alternative](results/unranked/2026-12-07-tensornom4d-qwen4-35b-a3b-9a2888.json) |

The alternative is an actual measured optimization, not a replacement for the pinned T3 recipe. The context allocation and MTP settings differ; therefore its speed is not directly ranked against the baseline. Both result logs include actual server usage, native timing and GPU-memory telemetry.

Use a recent Qwen4-capable llama.cpp build (support landed in December 2026). If necessary, run `python scripts/setup.py --force-download`.

## Exact commands

From the selected quant directory (both GGUF shards beside one another), with llama-server on PATH. Run each server command individually:

```sh
# T1 - low-end: UD-Q2_K_XL, 16 GB
llama-server -m Qwen4-35B-A3B-UD-Q2_K_XL-00001-of-00002.gguf \
  -c 64000 -ngl 999 -fa 1 \
  --cache-type-k q4_0 --cache-type-v q4_0 \
  --spec-type none --override-kv qwen4exp.expert_used_count=int:8 \
  --n-cpu-moe 8 --moe-cache-mib 0 --override-tensor '^per_layer_token_embd\.weight$=CPU' \
  --load-mode mmap --lazy-mode on --fit off \
  --no-cache-prompt --parallel 1 --host 127.0.0.1 --port 8080

# T2 - med-end: UD-Q4_K_M, 24 GB
llama-server -m Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf \
  -c 128000 -ngl 999 -fa 1 \
  --cache-type-k q4_0 --cache-type-v q4_0 \
  --spec-type none --override-kv qwen4exp.expert_used_count=int:8 \
  --n-cpu-moe 6 --moe-cache-mib 0 --override-tensor '^per_layer_token_embd\.weight$=CPU' \
  --load-mode mmap --lazy-mode on --fit off \
  --no-cache-prompt --parallel 1 --host 127.0.0.1 --port 8080

# T3 - high-end: UD-Q4_K_M, 32 GB
llama-server -m Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf \
  -c 240000 -ngl 999 -fa 1 \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --spec-type none --override-kv qwen4exp.expert_used_count=int:8 \
  --n-cpu-moe 0 --moe-cache-mib 0 --override-tensor '^per_layer_token_embd\.weight$=CPU' \
  --load-mode mmap --lazy-mode on --fit off \
  --no-cache-prompt --parallel 1 --host 127.0.0.1 --port 8080

# T4 - time-traveler: Q8_0, >32 GB
llama-server -m Qwen4-35B-A3B-Q8_0-00001-of-00002.gguf \
  -c 262144 -ngl 999 -fa 1 \
  --cache-type-k f16 --cache-type-v f16 \
  --spec-type none --override-kv qwen4exp.expert_used_count=int:8 \
  --n-cpu-moe 0 --moe-cache-mib 0 --override-tensor '^per_layer_token_embd\.weight$=CPU' \
  --load-mode mmap --lazy-mode on --fit off \
  --no-cache-prompt --parallel 1 --host 127.0.0.1 --port 8080

```

From the repository root, in a second terminal, use the preset matching your tier:

```sh
# T1 - low-end
python benchmarks/inference-speed/qwen4-35b-a3b/probe.py --preset Prompt_35_000_tkn.txt
# T2 - med-end
python benchmarks/inference-speed/qwen4-35b-a3b/probe.py --preset Prompt_75_000_tkn.txt
# T3 - high-end
python benchmarks/inference-speed/qwen4-35b-a3b/probe.py --preset Prompt_120_000_tkn.txt
# T4 - time-traveler
python benchmarks/inference-speed/qwen4-35b-a3b/probe.py --preset Prompt_120_000_tkn.txt
```

One untimed warmup, then three measured runs of the selected long prompt with thinking off, maximum 400 reply tokens and no prompt cache reuse. The OVERALL median decode throughput and median TTFT are the required metrics. Nominal prompt sizes are inherited from the original benchmark and actual tokenization can differ by model.

### Automated path

```sh
python scripts/setup.py
python scripts/run_benchmark.py
```

Choose `qwen4-35b-a3b` and your tier. The runner downloads both pinned shards (with resume support) into `tools/models/<quant>/`, reuses files that are already present, and passes only the first shard to llama-server. To reuse an exact Unsloth model already on disk, use `--model <path-to-first-shard>`; keep the second shard alongside it. Other quantizers are not interchangeable.

## Result fields

Record the usual metrics, hardware, exact tool version and raw log. Ranked rows also match the following recipe fields:

| Result field | Value |
|---|---|
| `model_family` | `qwen4-35b-a3b` |
| `variant.repo_id` | `unsloth/Qwen4-35B-A3B-GGUF` |
| `variant.file` | First shard basename for the selected tier |
| `variant.shards` | Ordered list of both repo-relative paths from `config/benchmark_types.json` |
| `variant.quantization` | `UD-Q2_K_XL` / `UD-Q4_K_M` / `UD-Q4_K_M` / `Q8_0` |
| `settings.n_gpu_layers` | `999` |
| `settings.context_length` | `64000` / `128000` / `240000` / `262144` |
| `settings.kv_cache_quant` | `q4_0` / `q4_0` / `q8_0` / `f16` |
| `settings.mtp_enabled` | `false` |
| `settings.flash_attn` | `1` |
| `settings.expert_used_count` | `8` |
| `settings.n_cpu_moe` | `8` / `6` / `0` / `0` |
| `settings.moe_cache_mib` | `0` |
| `settings.engram_placement` | `cpu` |
| `settings.load_mode` | `mmap` |
| `settings.lazy_mode` | `on` |
| `settings.fit_enabled` | `false` |
| `settings.token_count_method` | `usage.completion_tokens` (v1.1 only) |
| `settings.prompt_tokens` | `35000` / `75000` / `120000` / `120000` |

The automated runner records the fields and writes the JSON and raw log to the appropriate tier. Manually measured alternatives (including MTP, another quantizer, different CPU expert offload or other context sizes) belong under `results/unranked/`. Validate with `python scripts/validate_results.py`, then contribute both files via PR as described in [CONTRIBUTING.md](../../../CONTRIBUTING.md).

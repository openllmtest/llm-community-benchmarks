# LLM Community Benchmarks

Community-collected **local inference performance**. Choose the best engine, model quantization and context for your hardware. We standardize the measurement, not your hardware or software stack.

## Leaderboard

<!-- leaderboard:begin -->
### Inference speed

One leaderboard of measured local inference stacks, sorted by median decode speed. Filter by model and workload before comparing speeds; hardware, engine, quantization and runtime settings are contributor choices. No tiers.

[Download/open the interactive leaderboard](LEADERBOARD.html) for sorting and filters. Filter by model and workload for like-for-like comparisons. Decode is the median; peak decode is the fastest full measured repetition, not an instantaneous burst. Prefill is estimated from input tokens / TTFT (legacy v1.1 uses the reported medians). Memory: ded. = dedicated, unif. = unified, (?) = unreported. Click a contributor to see the full result.

_7 historical result(s) appear with no-data for incompatible token rates and sort below measured decode rates. v1.0 reported stream chunks, not tokens; original chunk rates appear in Comment. Missing measurements and metadata are marked no-data._

<table>
<thead><tr>
<th nowrap>Model</th>
<th nowrap>Prefill est. t/s</th>
<th nowrap>Decode t/s</th>
<th nowrap>Peak decode t/s</th>
<th nowrap>GPU</th>
<th nowrap>Memory</th>
<th nowrap>Engine</th>
<th nowrap>Build</th>
<th nowrap>GPU driver</th>
<th nowrap>Quant</th>
<th nowrap>Workload</th>
<th nowrap>Input tokens</th>
<th nowrap>Context</th>
<th nowrap>KV</th>
<th nowrap>Speculation</th>
<th nowrap>TTFT s</th>
<th nowrap>Output tokens</th>
<th nowrap>Contributor</th>
<th nowrap>Date</th>
<th nowrap>Protocol</th>
<th nowrap>Thinking</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>24217.1</td>
<td nowrap>477.18</td>
<td nowrap>493.47</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB ded.</td>
<td nowrap>basalt</td>
<td nowrap>v0.7.1</td>
<td nowrap>621.47</td>
<td nowrap>NVFP4</td>
<td nowrap>250K</td>
<td nowrap>255321</td>
<td nowrap>491520</td>
<td nowrap>int8</td>
<td nowrap>mtp</td>
<td nowrap>10.543</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/2026-12-08-tensornom4d-qwen4-35b-a3b-basalt-max-250000-be1db8.json">TensorNom4d</a></td>
<td nowrap>2026-12-08</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>491,520 context; all 10,240 expert slots…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>25145.2</td>
<td nowrap>442.16</td>
<td nowrap>459.8</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB ded.</td>
<td nowrap>basalt</td>
<td nowrap>v0.7.1</td>
<td nowrap>621.47</td>
<td nowrap>NVFP4</td>
<td nowrap>120K</td>
<td nowrap>120496</td>
<td nowrap>491520</td>
<td nowrap>int8</td>
<td nowrap>mtp</td>
<td nowrap>4.792</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/2026-12-08-tensornom4d-qwen4-35b-a3b-basalt-max-120000-abc042.json">TensorNom4d</a></td>
<td nowrap>2026-12-08</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>491,520 context; all 10,240 expert slots…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>24580</td>
<td nowrap>425.169</td>
<td nowrap>432.282</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB ded.</td>
<td nowrap>basalt</td>
<td nowrap>v0.7.1</td>
<td nowrap>621.47</td>
<td nowrap>NVFP4</td>
<td nowrap>120K</td>
<td nowrap>120496</td>
<td nowrap>240000</td>
<td nowrap>int8</td>
<td nowrap>mtp</td>
<td nowrap>4.902</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/2026-12-08-tensornom4d-qwen4-35b-a3b-basalt-mtp-8cfe2a.json">TensorNom4d</a></td>
<td nowrap>2026-12-08</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>Basalt mtp; 240K allocation, full expert…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>28190.8</td>
<td nowrap>376.427</td>
<td nowrap>392.645</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB ded.</td>
<td nowrap>basalt</td>
<td nowrap>v0.7.1</td>
<td nowrap>621.47</td>
<td nowrap>NVFP4</td>
<td nowrap>120K</td>
<td nowrap>120496</td>
<td nowrap>240000</td>
<td nowrap>int8</td>
<td nowrap>dflash2</td>
<td nowrap>4.274</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/2026-12-08-tensornom4d-qwen4-35b-a3b-basalt-dflash2-b370db.json">TensorNom4d</a></td>
<td nowrap>2026-12-08</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>Basalt dflash2; 240K allocation, full expert…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>27800.1</td>
<td nowrap>271.18</td>
<td nowrap>271.929</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB ded.</td>
<td nowrap>basalt</td>
<td nowrap>v0.7.1</td>
<td nowrap>621.47</td>
<td nowrap>NVFP4</td>
<td nowrap>120K</td>
<td nowrap>120496</td>
<td nowrap>240000</td>
<td nowrap>int8</td>
<td nowrap>off</td>
<td nowrap>4.334</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/2026-12-08-tensornom4d-qwen4-35b-a3b-basalt-off-a284a2.json">TensorNom4d</a></td>
<td nowrap>2026-12-08</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>Basalt off; 240K allocation, full expert…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>5994.83</td>
<td nowrap>135.3</td>
<td nowrap>136.9</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b13043</td>
<td nowrap>no-data</td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>120K</td>
<td nowrap>120496</td>
<td nowrap>128000</td>
<td nowrap>q8_0</td>
<td nowrap>mtp</td>
<td nowrap>20.1</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/unranked/2026-12-07-tensornom4d-qwen4-35b-a3b-9a2888.json">TensorNom4d</a></td>
<td nowrap>2026-12-07</td>
<td nowrap>1.1</td>
<td nowrap>off</td>
<td nowrap>MTP on (2 drafts), 128k allocation; 120496…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>6147.76</td>
<td nowrap>101.4</td>
<td nowrap>102.4</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b13043</td>
<td nowrap>no-data</td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>120K</td>
<td nowrap>120496</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>off</td>
<td nowrap>19.6</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/high-end/2026-12-07-tensornom4d-qwen4-35b-a3b-eca743.json">TensorNom4d</a></td>
<td nowrap>2026-12-07</td>
<td nowrap>1.1</td>
<td nowrap>off</td>
<td nowrap>MTP off, 240k allocation; 120496 actual prompt…</td>
</tr>
<tr>
<td nowrap>qwen3.8-27b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>GB10</td>
<td nowrap>128GB unif.</td>
<td nowrap>llama.cpp</td>
<td nowrap>b10612</td>
<td nowrap>no-data</td>
<td nowrap>Q8_0</td>
<td nowrap>120K</td>
<td nowrap>no-data</td>
<td nowrap>262144</td>
<td nowrap>f16</td>
<td nowrap>mtp</td>
<td nowrap>627.6</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen3.8-27b/results/time-traveler/2026-08-24-emancypage-qwen3.8-27b-e15f92.json">emancypage</a></td>
<td nowrap>2026-08-24</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 9 chunks/s. NVIDIA GB10 unified memory…</td>
</tr>
<tr>
<td nowrap>qwen3.8-27b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>GB10</td>
<td nowrap>128GB unif.</td>
<td nowrap>SGLang</td>
<td nowrap>0.0.0.dev1+g5f55db35e</td>
<td nowrap>no-data</td>
<td nowrap>NVFP4</td>
<td nowrap>120K</td>
<td nowrap>no-data</td>
<td nowrap>262144</td>
<td nowrap>fp8_e4m3</td>
<td nowrap>DFLASH</td>
<td nowrap>0.7</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen3.8-27b/results/unranked/2026-08-24-emancypage-qwen3.8-27b-default-b7a371.json">emancypage</a></td>
<td nowrap>2026-08-24</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 7.9 chunks/s. Warm-cache TTFT. Default…</td>
</tr>
<tr>
<td nowrap>qwen3.8-27b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b10582</td>
<td nowrap>no-data</td>
<td nowrap>UD-Q4_K_XL</td>
<td nowrap>120K</td>
<td nowrap>no-data</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>mtp</td>
<td nowrap>73</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen3.8-27b/results/high-end/2026-08-23-tensornom4d-qwen3.8-27b-204ff1.json">TensorNom4d</a></td>
<td nowrap>2026-08-23</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 63.9 chunks/s. PCIE 3.0</td>
</tr>
<tr>
<td nowrap>qwen3.8-27b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b10582</td>
<td nowrap>no-data</td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>75K</td>
<td nowrap>no-data</td>
<td nowrap>128000</td>
<td nowrap>q4_0</td>
<td nowrap>mtp</td>
<td nowrap>34.5</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen3.8-27b/results/unranked/2026-08-23-tensornom4d-qwen3.8-27b-34a8f5.json">TensorNom4d</a></td>
<td nowrap>2026-08-23</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 82.7 chunks/s. PCIE 3.0</td>
</tr>
<tr>
<td nowrap>qwen3.8-27b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b10488</td>
<td nowrap>no-data</td>
<td nowrap>UD-Q4_K_XL</td>
<td nowrap>120K</td>
<td nowrap>no-data</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>mtp</td>
<td nowrap>69.3</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen3.8-27b/results/high-end/2026-08-25-lasq88-qwen3.8-27b-459289.json">lasq88</a></td>
<td nowrap>2026-08-25</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 70.6 chunks/s.</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b13043</td>
<td nowrap>no-data</td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>120K</td>
<td nowrap>no-data</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>off</td>
<td nowrap>18.9</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/high-end/2026-12-07-tensornom4d-qwen4-35b-a3b-53af25.json">TensorNom4d</a></td>
<td nowrap>2026-12-07</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 106.4 chunks/s. Unsloth UD-Q4_K_M…</td>
</tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>no-data</td>
<td nowrap>RTX 5090</td>
<td nowrap>32GB (?)</td>
<td nowrap>llama.cpp</td>
<td nowrap>b13043</td>
<td nowrap>no-data</td>
<td nowrap>Q4_K_M</td>
<td nowrap>120K</td>
<td nowrap>no-data</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>off</td>
<td nowrap>18.1</td>
<td nowrap>no-data</td>
<td nowrap><a href="benchmarks/inference-speed/qwen4-35b-a3b/results/unranked/2026-12-07-tensornom4d-qwen4-35b-a3b-aaf630.json">TensorNom4d</a></td>
<td nowrap>2026-12-07</td>
<td nowrap>1.0</td>
<td nowrap>no-data</td>
<td nowrap>Legacy: 116 chunks/s. Qwen4 baseline: LM Studio…</td>
</tr>
</tbody></table>

<!-- leaderboard:end -->

## Quick start

1. Clone this repository. Python 3.9+ is sufficient; no dependencies are required. `python scripts/setup.py` checks the shared workloads without installing an engine. Use `--install-llama-cpp` only if you specifically want that optional installer.
2. Start your own **dedicated benchmark** inference server exposing an OpenAI-compatible `/v1/chat/completions` endpoint. Disable prompt caching, allow one concurrent request, and leave all other engine, quantization, context and speculative decoding choices to yourself. Do not benchmark a server serving other users or applications.
3. Copy `benchmarks/inference-speed/metadata.example.json` into an editable file, record your actual hardware, installed engine/build, model source/quantization, driver, context, KV and speculation. Save a sanitized server configuration or startup log.
4. Run the common probe (choose any supported workload that fits your configuration):

```sh
python scripts/run_benchmark.py --url http://127.0.0.1:8080/v1 --model-id YOUR_MODEL_ALIAS --metadata my-metadata.json --preset Prompt_120_000_tkn.txt --server-log server-config.txt --confirm-isolated
```

The runner sends an untimed warmup and three fresh measured requests, then writes the result JSON and raw SSE evidence directly under `benchmarks/inference-speed/<model-family>/results/`. It does **not** install, download, start, stop or reconfigure your engine. For an authenticated server, provide `--api-key-env YOUR_ENV_VARIABLE`; never place credentials in logs or metadata.

5. Run `python scripts/validate_results.py`, then open a PR with the new result pair. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [protocol](benchmarks/inference-speed/PROTOCOL.md).

## Suggested configurations (not requirements)

- [Qwen4-35B-A3B](benchmarks/inference-speed/qwen4-35b-a3b/README.md)
- [Qwen3.8-27B](benchmarks/inference-speed/qwen3.8-27b/README.md)

Basalt, llama.cpp, vLLM, SGLang, MLX, Strata and other engines are welcome if they provide usable reported token counts (or a faithful adapter to the common protocol). No engine is assumed best on every platform. Report unified memory and CPU offload honestly. Different checkpoints, quantizations and prompt sizes are not interchangeable quality/performance comparisons.

## Layout and automation

- `benchmarks/inference-speed/PROTOCOL.md`: the common protocol, v1.2.
- `benchmarks/inference-speed/test-data/`: four unchanged, shared prompt presets.
- `benchmarks/inference-speed/<model>/results/`: new append-only JSON + raw evidence pairs. Existing legacy tier folders stay unchanged.
- `config/benchmark_types.json`: active workloads and rules; the archived v1.1 config is for historical validation only.
- `schema/result.schema.json`, `scripts/validate_results.py`, `scripts/speed_protocol.py`: validation.
- `LEADERBOARD.md` and `LEADERBOARD.html`: generated Markdown and a self-contained filterable HTML table. Download/open the HTML locally (GitHub's Markdown viewer does not run JavaScript). CI validates and regenerates both on merge.

Results whose `supersedes` field references an older result replace that row; otherwise each measured run remains visible. v1.1 uses actual token counts and remains visible with legacy metadata; v1.0 rows remain visible as historical entries, with no-data for token rates and the original chunk rates noted in the comments. Nothing is sent to GitHub by the runner.

## Attribution

The code snippets embedded in the [shared prompt presets](benchmarks/inference-speed/test-data/) are taken from the [LongBench v2](https://arxiv.org/html/2412.15204v1) dataset (Bai et al., 2024).

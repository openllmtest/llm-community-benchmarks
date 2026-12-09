# Inference-speed protocol v1.2 ? engine-neutral

**Standardize the measurement, not the inference stack.** No VRAM tiers or mandatory model pack, quant, engine, build, context allocation, KV format or speculative decoding strategy. Record the actual settings. A newer, more efficient engine is a valid configuration, not a protocol violation. The leaderboard sorts by median decode t/s; filter by the same base model, workload, quantization and relevant settings for a meaningful comparison.

## Workloads and measurement

Choose an unchanged prompt from [test-data](test-data/): 35K, 75K, 120K or 250K nominal tokens. Actual token counts depend on tokenizer/template; report the server counts. Context capacity must fit actual input and output. Do not truncate the prompt. Short/structured peak tests are separate experiments, not comparable to these presets.

- Start an isolated local OpenAI-compatible server, choose a model alias, disable prompt/prefix/conversation cache reuse **server-side**, and run one request at a time. Record engine-specific flags and memory placement instead of assuming all GPU layers are resident. No other inference workloads running on it.
- Use an untimed 40-token warmup on a short prompt (or record an actual preceding warm workload). Run the chosen complete preset as one user message three times. `max_tokens=400`, streamed, request `stream_options.include_usage=true` (server must supply actual `usage.prompt_tokens` and `usage.completion_tokens`). Record thinking mode, sampling and any engine-specific request flags; thinking off is suggested, not compulsory. The same actual configuration must be used for all three runs.
- Use a monotonic client clock. TTFT is elapsed time from submitting the request to the first nonempty content/reasoning delta. Decode t/s = actual server completion tokens / elapsed seconds between the first and last nonempty content/reasoning delta. Chunk count is diagnostic only; never use it as the token numerator. A response with missing/invalid usage or too few deltas cannot be measured. Early EOS is allowed; report the actual output count (up to 400).
- For each measured request, confirm `usage.prompt_tokens_details.cached_tokens == 0` if reported. If the engine does not expose the counter, set `cached_tokens: null` and `settings.cache_evidence: server-config`; attach evidence of the cache-disabled settings or truly fresh session. Any positive cache count fails the protocol. Never time a warmed prompt-cache hit.
- Record median of **three** decode values and TTFTs. Estimated prefill is median of each input-token count / client TTFT. This includes overhead and first-token work; optional `native_prefill_tps` and `native_decode_tps` are kept separate. Median input and actual output counts are recorded. Optional peak rates, power and VRAM metrics may be included but never determine default sorting.

## Reproduction

Use [scripts/run_benchmark.py](../../scripts/run_benchmark.py) (stdlib only) and [metadata.example.json](metadata.example.json). It attaches only to a deliberately selected endpoint and requires `--confirm-isolated`. It does not install or manage any server. Engines with different API protocols can submit a faithful equivalent using the same methodology and actual token counts. Use `settings.request_extras` to record nonstandard sampling/template flags if needed; these cannot override the pinned prompt, request count, stream or output budget. See [CONTRIBUTING.md](../../CONTRIBUTING.md).

Submit one JSON and matching raw log per three-request pass directly under `<model-family>/results/`, with exactly three `measurements`. `scripts/speed_protocol.py` verifies medians, context bounds, cache evidence and the common pins. Raw evidence includes the actual startup/configuration and measured SSE usage; redact secrets and personal paths only. `settings.prompt_preset` identifies the unchanged file. The runner also records its SHA-256.

## Historical results

Version 1.1 used the same actual-token timing method but prescribed VRAM-tier recipes. Those recorded results remain visible; unreported fields are marked unknown/blank, and estimated prefill uses the legacy medians when available. Version 1.0 measured SSE chunks, not actual tokens, so those immutable files remain out of the leaderboard. New v1.2 results have no tier folders. The [archived v1.1 configuration](../../config/legacy_inference_speed_v1.1.json) is only used to validate old files, not to constrain current submissions.

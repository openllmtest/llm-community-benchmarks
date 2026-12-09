## What I measured

- Model family, model source/revision, weight quantization:
- Engine / exact build:
- GPU / dedicated or unified memory (or CPU-only + RAM):
- GPU driver / OS:
- Workload (35K, 75K, 120K or 250K nominal):
- Configured context, KV quantization, speculation, thinking mode:
- Median prefill / median decode / peak decode (t/s):

## Checklist for a result submission

- [ ] I used the shared v1.2 workload and measurement rules in `benchmarks/inference-speed/PROTOCOL.md`, with my actual engine and settings. No tiers or prescribed builds.
- [ ] I ran an isolated server, one request at a time, no prompt-cache reuse, and measured three repetitions with server-reported token counts.
- [ ] I recorded my actual hardware, memory kind, driver, OS, model files, engine build, quantization and runtime settings; missing driver data is marked unknown or n/a.
- [ ] I included the per-request measurements and sanitized raw configuration/usage evidence as a JSON + raw text pair directly under the model's `results/` folder.
- [ ] I only added result files (corrections use `supersedes`); existing results and prompts are immutable.
- [ ] I ran `python scripts/validate_results.py` and `python scripts/test_benchmark_config.py`. I did not manually edit the generated leaderboard.

For tooling or documentation changes rather than result submissions, describe the changes and tests here.

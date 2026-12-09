# Qwen4-35B-A3B

This MoE model can run with different engines and quantization formats. All configurations are welcome under [v1.2](../PROTOCOL.md). Suggested starting points (not required):

- **Portable GGUF:** [Unsloth Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), llama.cpp-compatible backend; pick a quant that fits. Record GPU/CPU expert placement, active expert count, KV and speculation.
- **Blackwell-optimized:** [Basalt](https://github.com/jesdga95/basalt) and [NVFP4 pack](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt). Our RTX 5090 tests used version 0.7.1, INT8 KV, PLE in RAM, 8 active experts and one concurrent request. All-expert residency and capacity depend on hardware and other GPU load. Test MTP, DFlash2 or speculation off as appropriate. No assumption that this is best on GB10 or other architectures.
- Other compatible engines and native formats are welcome. Record their exact model revision, engine/version, quant, context, settings and hardware.

Results go directly into `results/`. Existing tier folders contain historical submissions and remain immutable. Use the shared runner and prompts (35K/75K/120K/250K). Do not compare across different prompts as if identical.

The model-folder `probe.py` is archived for v1.1 provenance and guarded against accidental execution; use the common `scripts/run_benchmark.py` for new submissions.

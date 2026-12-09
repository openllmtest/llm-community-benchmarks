# Qwen3.8-27B

Use any compatible engine and quantization under [v1.2](../PROTOCOL.md), such as the [Unsloth GGUF collection](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) with llama.cpp, or other supported native formats. Choose a context that fits your selected shared prompt. Report actual model source, engine version, quantization, KV, speculative decoding, memory placement and driver.

There are no hardware tiers or pinned MTP/quant settings. Historical tier folders remain immutable, and new results go directly into `results/`. Compare against the same base model and workload, not the MoE Qwen4 model as though they were identical.

The model-folder `probe.py` is archived for v1.1 provenance and guarded against accidental execution; use the common `scripts/run_benchmark.py` for new submissions.

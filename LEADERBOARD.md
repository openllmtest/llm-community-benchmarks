# LLM Community Benchmarks: Leaderboard

Community-contributed results for local LLM inference. Every row is a single run submitted via pull request; this file is regenerated automatically on merge.

Tables are upsert-style: each contributor shows their latest run per tier (or per condition in the unranked table). Submitting the same setup again replaces that row, while older files stay under results/ and still count toward points.

Want to add your hardware? Read [CONTRIBUTING.md](CONTRIBUTING.md).

## Inference speed

Single-stream decode throughput on local hardware (llama-server + the model group's pinned probe). Rows are ranked within the same model, VRAM tier and protocol version. Protocol v1.1 counts actual completion tokens; v1.0 counted streamed chunks and is historical only. Protocol: benchmarks/inference-speed/PROTOCOL.md

### qwen3.8-27b / T1 - low-end (16 GB) / v1.1

_No ranked results in this tier yet._

### qwen3.8-27b / T2 - med-end (24 GB) / v1.1

_No ranked results in this tier yet._

### qwen3.8-27b / T3 - high-end (32 GB) / v1.1

_No ranked results in this tier yet._

### qwen3.8-27b / T4 - time-traveler (>32 GB) / v1.1

_No ranked results in this tier yet._

### qwen4-35b-a3b / T1 - low-end (16 GB) / v1.1

_No ranked results in this tier yet._

### qwen4-35b-a3b / T2 - med-end (24 GB) / v1.1

_No ranked results in this tier yet._

### qwen4-35b-a3b / T3 - high-end (32 GB) / v1.1

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>tok/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap>1</td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>TensorNom4d</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>101.4</td>
<td nowrap>19.6</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>2026-12-07</td>
<td nowrap>MTP off, 240k allocation; 120496 actual prompt…</td>
</tr>
</tbody></table>

### qwen4-35b-a3b / T4 - time-traveler (>32 GB) / v1.1

_No ranked results in this tier yet._

### qwen4-35b-a3b / unranked / v1.1

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>tok/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap></td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>TensorNom4d</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>135.3</td>
<td nowrap>20.1</td>
<td nowrap>128000</td>
<td nowrap>q8_0</td>
<td nowrap>2026-12-07</td>
<td nowrap>MTP on (2 drafts), 128k allocation; 120496…</td>
</tr>
</tbody></table>

### qwen3.8-27b / T3 - high-end (32 GB) / v1.0 (legacy chunk counts)

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>chunks/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap>1</td>
<td nowrap>UD-Q4_K_XL</td>
<td nowrap>lasq88</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>70.6</td>
<td nowrap>69.3</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>2026-08-25</td>
<td nowrap></td>
</tr>
<tr>
<td nowrap>2</td>
<td nowrap>UD-Q4_K_XL</td>
<td nowrap>TensorNom4d</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>63.9</td>
<td nowrap>73</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>2026-08-23</td>
<td nowrap>PCIE 3.0</td>
</tr>
</tbody></table>

### qwen3.8-27b / T4 - time-traveler (>32 GB) / v1.0 (legacy chunk counts)

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>chunks/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap>1</td>
<td nowrap>Q8_0</td>
<td nowrap>emancypage</td>
<td nowrap>NVIDIA GB10 (128 GB unified memory)</td>
<td nowrap>9</td>
<td nowrap>627.6</td>
<td nowrap>262144</td>
<td nowrap>f16</td>
<td nowrap>2026-08-24</td>
<td nowrap>NVIDIA GB10 unified memory; Vulkan arm64…</td>
</tr>
</tbody></table>

### qwen3.8-27b / unranked / v1.0 (legacy chunk counts)

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>chunks/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap></td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>TensorNom4d</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>82.7</td>
<td nowrap>34.5</td>
<td nowrap>128000</td>
<td nowrap>q4_0</td>
<td nowrap>2026-08-23</td>
<td nowrap>PCIE 3.0</td>
</tr>
<tr>
<td nowrap></td>
<td nowrap>NVFP4</td>
<td nowrap>emancypage</td>
<td nowrap>NVIDIA GB10 (128 GB unified memory)</td>
<td nowrap>7.9</td>
<td nowrap>0.7</td>
<td nowrap>262144</td>
<td nowrap>fp8_e4m3</td>
<td nowrap>2026-08-24</td>
<td nowrap>Default GX10 SGLang NVFP4+DFlash2; runs 2-3…</td>
</tr>
</tbody></table>

### qwen4-35b-a3b / T3 - high-end (32 GB) / v1.0 (legacy chunk counts)

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>chunks/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap>1</td>
<td nowrap>UD-Q4_K_M</td>
<td nowrap>TensorNom4d</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>106.4</td>
<td nowrap>18.9</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>2026-12-07</td>
<td nowrap>Unsloth UD-Q4_K_M; Qwen4 T3 baseline</td>
</tr>
</tbody></table>

### qwen4-35b-a3b / unranked / v1.0 (legacy chunk counts)

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Quant</th>
<th nowrap>Contributor</th>
<th nowrap>Hardware</th>
<th nowrap>chunks/s</th>
<th nowrap>TTFT s</th>
<th nowrap>Ctx</th>
<th nowrap>KV</th>
<th nowrap>Date</th>
<th nowrap>Comment</th>
</tr></thead>
<tbody>
<tr>
<td nowrap></td>
<td nowrap>Q4_K_M</td>
<td nowrap>TensorNom4d</td>
<td nowrap>NVIDIA GeForce RTX 5090 (32 GB)</td>
<td nowrap>116</td>
<td nowrap>18.1</td>
<td nowrap>240000</td>
<td nowrap>q8_0</td>
<td nowrap>2026-12-07</td>
<td nowrap>Qwen4 baseline: LM Studio settings, standalone…</td>
</tr>
</tbody></table>

## Top contributors

1 pt per live result · +2 one-time for the first submission on a given GPU within a tier (VRAM pin); superseded results score no points.

<table>
<thead><tr>
<th nowrap>#</th>
<th nowrap>Contributor</th>
<th nowrap>Points</th>
<th nowrap>Results</th>
<th nowrap>Unique GPUs</th>
</tr></thead>
<tbody>
<tr>
<td nowrap>1</td>
<td nowrap>TensorNom4d</td>
<td nowrap>8</td>
<td nowrap>6</td>
<td nowrap>1</td>
</tr>
<tr>
<td nowrap>2</td>
<td nowrap>emancypage</td>
<td nowrap>4</td>
<td nowrap>2</td>
<td nowrap>1</td>
</tr>
<tr>
<td nowrap>3</td>
<td nowrap>lasq88</td>
<td nowrap>1</td>
<td nowrap>1</td>
<td nowrap>1</td>
</tr>
</tbody></table>

---

_9 live result(s) (5 ranked, 4 unranked), 3 contributor(s). Generated automatically by `scripts/generate_leaderboard.py`. Do not edit this file directly._

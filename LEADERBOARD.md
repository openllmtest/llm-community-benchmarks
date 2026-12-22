# LLM Community Benchmarks: Leaderboard

Community-contributed results for local LLM inference. Every row is a single run submitted via pull request; this file is regenerated automatically on merge.

All comparable runs appear together, ordered by median generation speed. Model and workload filters are essential for like-for-like comparisons. Superseded files remain in history.

Want to add your hardware? Read [CONTRIBUTING.md](CONTRIBUTING.md).

## Inference speed

Runs are grouped by model. Within each group, median decode speed is ordered from highest to lowest, with GPU name breaking ties. Filter by workload for comparable speeds. Hardware, engine, quantization and runtime settings are contributor choices.

[Download/open the interactive leaderboard](LEADERBOARD.html) for sorting and filters. Filter by model and workload for like-for-like comparisons. Decode is the median; peak decode is the fastest full measured repetition, not an instantaneous burst. Prefill is estimated from input tokens / TTFT (legacy v1.1 uses the reported medians). Memory: ded. = dedicated, unif. = unified, (?) = unreported. Click a contributor to see the full result.

_7 historical result(s) are preserved in the repository but excluded: v1.0 counted stream chunks, not actual tokens. Missing metadata in comparable results is marked no-data._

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
<tbody aria-label="omega-1b">
<tr class="model-group"><th scope="rowgroup" colspan="22">omega-1b</th></tr>
<tr>
<td nowrap>omega-1b</td>
<td nowrap>10954.15</td>
<td nowrap>439.34</td>
<td nowrap>574.97</td>
<td nowrap>RTX 5070 Ti Laptop GPU</td>
<td nowrap>12GB ded.</td>
<td nowrap>Omega PyTorch CUDA Graphs</td>
<td nowrap>2026.12.21 / torch 2.13.0+cu130</td>
<td nowrap>591.86</td>
<td nowrap>BF16</td>
<td nowrap>35K</td>
<td nowrap>86649</td>
<td nowrap>524288</td>
<td nowrap>none (recurrent, no KV cache)</td>
<td nowrap>none</td>
<td nowrap>7.91</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/omega-1b/results/2026-12-21-l2694923722-hash-omega-1b-3dceb6.json">l2694923722-hash</a></td>
<td nowrap>2026-12-21</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>1,000,335,360 parameters. 10B continuation…</td>
</tr>
<tr>
<td nowrap>omega-1b</td>
<td nowrap>6958.36</td>
<td nowrap>339.01</td>
<td nowrap>345.85</td>
<td nowrap>RTX 5070 Ti Laptop GPU</td>
<td nowrap>12GB ded.</td>
<td nowrap>Omega PyTorch CUDA Graphs</td>
<td nowrap>2026.12.21 / torch 2.13.0+cu130</td>
<td nowrap>591.86</td>
<td nowrap>BF16</td>
<td nowrap>120K</td>
<td nowrap>279131</td>
<td nowrap>524288</td>
<td nowrap>none (recurrent, no KV cache)</td>
<td nowrap>none</td>
<td nowrap>40.114</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/omega-1b/results/2026-12-21-l2694923722-hash-omega-1b-08df1e.json">l2694923722-hash</a></td>
<td nowrap>2026-12-21</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>1,000,335,360 parameters. 10B continuation…</td>
</tr>
</tbody>
<tbody aria-label="omega-2-55m">
<tr class="model-group"><th scope="rowgroup" colspan="22">omega-2-55m</th></tr>
<tr>
<td nowrap>omega-2-55m</td>
<td nowrap>86646.37</td>
<td nowrap>3528.2</td>
<td nowrap>3544.4</td>
<td nowrap>RTX 5070 Ti Laptop GPU</td>
<td nowrap>12GB ded.</td>
<td nowrap>Omega PyTorch CUDA Graphs</td>
<td nowrap>2026.12.21 / torch 2.13.0+cu130</td>
<td nowrap>591.86</td>
<td nowrap>FP32</td>
<td nowrap>35K</td>
<td nowrap>86649</td>
<td nowrap>524288</td>
<td nowrap>none (recurrent, no KV cache)</td>
<td nowrap>none</td>
<td nowrap>1</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/omega-2-55m/results/2026-12-21-l2694923722-hash-omega-2-55m-4d3355.json">l2694923722-hash</a></td>
<td nowrap>2026-12-21</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>2,552,960 parameters. Seed 41011, 524,288…</td>
</tr>
<tr>
<td nowrap>omega-2-55m</td>
<td nowrap>35653.42</td>
<td nowrap>1409.39</td>
<td nowrap>3244.62</td>
<td nowrap>RTX 5070 Ti Laptop GPU</td>
<td nowrap>12GB ded.</td>
<td nowrap>Omega PyTorch CUDA Graphs</td>
<td nowrap>2026.12.21 / torch 2.13.0+cu130</td>
<td nowrap>591.86</td>
<td nowrap>FP32</td>
<td nowrap>120K</td>
<td nowrap>279131</td>
<td nowrap>524288</td>
<td nowrap>none (recurrent, no KV cache)</td>
<td nowrap>none</td>
<td nowrap>7.829</td>
<td nowrap>400</td>
<td nowrap><a href="benchmarks/inference-speed/omega-2-55m/results/2026-12-21-l2694923722-hash-omega-2-55m-2a86d4.json">l2694923722-hash</a></td>
<td nowrap>2026-12-21</td>
<td nowrap>1.2</td>
<td nowrap>off</td>
<td nowrap>2,552,960 parameters. Seed 41011, 524,288…</td>
</tr>
</tbody>
<tbody aria-label="qwen4-35b-a3b">
<tr class="model-group"><th scope="rowgroup" colspan="22">qwen4-35b-a3b</th></tr>
<tr>
<td nowrap>qwen4-35b-a3b</td>
<td nowrap>24217.11</td>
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
<td nowrap>25145.24</td>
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
<td nowrap>24579.95</td>
<td nowrap>425.17</td>
<td nowrap>432.28</td>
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
<td nowrap>28190.84</td>
<td nowrap>376.43</td>
<td nowrap>392.65</td>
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
<td nowrap>27800.06</td>
<td nowrap>271.18</td>
<td nowrap>271.93</td>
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
</tbody>
</table>

---

_11 comparable result(s), 7 historical result(s), 4 contributor(s). Generated automatically by `scripts/generate_leaderboard.py`._

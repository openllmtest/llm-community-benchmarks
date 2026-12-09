# Shared prompt presets

Each unchanged text file contains long-context code snippets and a task list from LongBench v2 material. A partial response is expected because the common generation budget is 400 tokens; output quality is not scored.

| Preset | Nominal input size |
|---|---:|
| `Prompt_35_000_tkn.txt` | 35K |
| `Prompt_75_000_tkn.txt` | 75K |
| `Prompt_120_000_tkn.txt` | 120K |
| `Prompt_250_000_tkn.txt` | 250K |

Choose whichever fits your actual context, with output headroom. No tier determines the prompt. Record actual token counts; never trim or change the preset. New workloads require a protocol change rather than local edits. Compare results on the same model and preset.

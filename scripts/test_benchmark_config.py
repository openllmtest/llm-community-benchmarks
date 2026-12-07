"""Regression tests for model-specific inference-speed recipes (stdlib only)."""

import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import generate_leaderboard as leaderboard
import run_benchmark as runner
import validate_results as validator


class Qwen4RecipeTests(unittest.TestCase):
    model = "qwen4-35b-a3b"

    def setUp(self):
        self.cfg = runner.load_type_config()
        self.model_cfg = self.cfg["models"][self.model]
        self.recipe = self.model_cfg["recipes"]["high-end"]
        self.result = self.make_result("high-end", 32)

    def make_result(self, tier, vram):
        recipe = self.model_cfg["recipes"][tier]
        variant_keys = ("file", "quantization", "repo_id", "shards")
        return {
            "model_family": self.model,
            "hardware": {"gpu": "test GPU", "vram_gb": vram},
            "variant": {k: recipe[k] for k in variant_keys},
            "settings": {k: v for k, v in recipe.items() if k not in variant_keys},
        }

    def assert_band(self, data, expected):
        band, _ = validator.check_tier_conformance(
            data, self.model, self.cfg["tiers"], self.model_cfg["recipes"])
        self.assertEqual(band, expected)
        self.assertEqual(leaderboard.conformance(data, self.model, self.cfg)[0], expected)

    def test_all_four_tier_recipes_rank(self):
        for tier, size, quant in (("low-end", 16, "UD-Q2_K_XL"),
                                  ("med-end", 24, "UD-Q4_K_M"),
                                  ("high-end", 32, "UD-Q4_K_M"),
                                  ("time-traveler", 48, "Q8_0")):
            with self.subTest(tier=tier):
                result = self.make_result(tier, size)
                self.assert_band(result, tier)
                self.assertEqual(result["variant"]["quantization"], quant)
                self.assertEqual(len(result["variant"]["shards"]), 2)
                old = self.cfg["models"]["qwen3.8-27b"]
                for key in ("context_length", "kv_cache_quant"):
                    self.assertEqual(result["settings"][key], old["recipes"][tier][key])
                self.assertEqual(self.model_cfg["presets"][tier], old["presets"][tier])
        self.assertEqual(self.model_cfg["recipes"]["med-end"]["shards"], self.recipe["shards"])

    def test_changed_expert_or_memory_settings_do_not_rank(self):
        for key, value in (("expert_used_count", 4), ("n_cpu_moe", 1),
                           ("engram_placement", "gpu"), ("mtp_enabled", True),
                           ("prompt_tokens", 75000), ("lazy_mode", "off")):
            with self.subTest(key=key):
                result = copy.deepcopy(self.result)
                result["settings"][key] = value
                self.assert_band(result, None)

    def test_missing_experts_and_different_quantizer_do_not_rank(self):
        result = copy.deepcopy(self.result)
        del result["settings"]["expert_used_count"]
        self.assert_band(result, None)
        result = copy.deepcopy(self.result)
        result["variant"]["repo_id"] = "other/Qwen4-35B-A3B-GGUF"
        self.assert_band(result, None)
        result = copy.deepcopy(self.result)
        result["variant"]["shards"] = result["variant"]["shards"][:1]
        self.assert_band(result, None)

    def test_high_end_recipe_does_not_rank_on_other_vram_tiers(self):
        for size in (16, 24, 48):
            result = copy.deepcopy(self.result)
            result["hardware"]["vram_gb"] = size
            self.assert_band(result, None)

    def test_server_command_matches_recipe(self):
        for recipe in self.model_cfg["recipes"].values():
            args = runner.build_server_cmd("llama-server", recipe["file"], recipe, 8080)
            expected = {"-c": str(recipe["context_length"]), "-ngl": "999", "-fa": "1",
                    "--cache-type-k": recipe["kv_cache_quant"], "--cache-type-v": recipe["kv_cache_quant"],
                    "--spec-type": "none", "--override-kv": "qwen4exp.expert_used_count=int:8",
                    "--n-cpu-moe": str(recipe["n_cpu_moe"]), "--moe-cache-mib": "0",
                    "--override-tensor": r"^per_layer_token_embd\.weight$=CPU",
                    "--load-mode": "mmap", "--lazy-mode": "on", "--fit": "off"}
            for flag, value in expected.items():
                self.assertEqual(args[args.index(flag) + 1], value)
            self.assertIn("--no-cache-prompt", args)
            self.assertNotIn("--spec-draft-n-max", args)

    def test_qwen38_command_keeps_mtp(self):
        for recipe in self.cfg["models"]["qwen3.8-27b"]["recipes"].values():
            args = runner.build_server_cmd("llama-server", recipe["file"], recipe, 8080)
            self.assertEqual(args[args.index("--spec-type") + 1], "draft-mtp")
            self.assertEqual(args[args.index("--spec-draft-n-max") + 1], "2")
            self.assertNotIn("--override-kv", args)
            self.assertNotIn("--fit", args)

    def test_empty_leaderboard_shows_all_four_qwen4_tiers(self):
        lines, warnings = leaderboard.render_type("inference-speed", [], self.cfg)
        text = "\n".join(lines)
        for tier in range(1, 5):
            self.assertIn("qwen4-35b-a3b / T%d" % tier, text)
        self.assertFalse(warnings)

    def test_historical_protocol_values_are_not_rendered_on_the_current_leaderboard(self):
        old = self.make_result("high-end", 32)
        old.update(protocol_version="1.0", contributor="Tester",
                   date="2026-12-07", metrics={"token_generation_tps": 62.3, "ttft_s": 23.3})
        new = copy.deepcopy(old)
        new.update(protocol_version="1.1", metrics={"token_generation_tps": 140.0, "ttft_s": 23.3})
        new["settings"]["token_count_method"] = "usage.completion_tokens"
        rows = [{"id": str(i), "_model": self.model, "data": d} for i, d in enumerate((old, new))]
        lines, warnings = leaderboard.render_type("inference-speed", rows, self.cfg)
        text = "\n".join(lines)
        self.assertIn("T3 - high-end (32 GB) / v1.1", text)
        self.assertNotIn("T3 - high-end (32 GB) / v1.0", text)
        self.assertIn("<td nowrap>140</td>", text)
        self.assertNotIn("<td nowrap>62.3</td>", text)
        self.assertNotIn("<th nowrap>chunks/s</th>", text)
        self.assertIn("1 historical result(s) are preserved", text)
        self.assertTrue(rows[0]["_historical"])
        self.assertFalse(rows[1]["_historical"])
        self.assertFalse(warnings)

    def test_current_protocol_requires_actual_token_count_method(self):
        data = self.make_result("high-end", 32)
        data.update(protocol_version="1.1", metrics={"token_generation_tps": 140.0, "ttft_s": 23.3})
        path = str(Path(runner.ROOT) / "benchmarks/inference-speed" / self.model / "results/high-end/test.json")
        requirements = validator.load_type_requirements(runner.ROOT)
        errors, _ = validator.check_type_requirements(data, path, requirements)
        self.assertTrue(any("token_count_method" in error for error in errors))
        data["settings"]["token_count_method"] = "usage.completion_tokens"
        self.assertFalse(validator.check_type_requirements(data, path, requirements)[0])
        data["protocol_version"] = "1.0"
        del data["settings"]["token_count_method"]
        self.assertFalse(validator.check_type_requirements(data, path, requirements)[0])

    def test_split_model_downloads_missing_shard_only_and_reuses_both(self):
        files = self.recipe["shards"]
        repo = self.recipe["repo_id"]
        with tempfile.TemporaryDirectory() as tmp:
            first, second = (Path(tmp) / f for f in files)
            first.parent.mkdir(parents=True)
            first.touch()

            def fake_download(url, dest):
                Path(dest).touch()
                return True

            with mock.patch.object(runner, "MODELS_DIR", tmp), \
                    mock.patch.object(runner, "hf_size_mb", return_value=1), \
                    mock.patch.object(runner, "ask_yn", return_value=True), \
                    mock.patch.object(runner, "download_model", side_effect=fake_download) as download:
                result = runner.resolve_model(self.recipe["file"], repo, None, files)
                self.assertEqual(Path(result), first)
                download.assert_called_once_with(runner.hf_url(repo, files[1]), str(second))
                self.assertTrue(second.exists())
                self.assertEqual(Path(runner.resolve_model(self.recipe["file"], repo, None, files)), first)
                self.assertEqual(download.call_count, 1)

    def test_local_split_model_requires_all_shards_and_first_shard_path(self):
        files = self.recipe["shards"]
        with tempfile.TemporaryDirectory() as tmp:
            first, second = (Path(tmp) / Path(f).name for f in files)
            first.touch()
            with self.assertRaisesRegex(SystemExit, "missing GGUF shard"):
                runner.resolve_model(self.recipe["file"], self.recipe["repo_id"], str(first), files)
            second.touch()
            self.assertEqual(Path(runner.resolve_model(self.recipe["file"], self.recipe["repo_id"], str(first), files)), first)
            with self.assertRaisesRegex(SystemExit, "first shard"):
                runner.resolve_model(self.recipe["file"], self.recipe["repo_id"], str(second), files)


class ProbeTokenCountingTests(unittest.TestCase):
    @staticmethod
    def sse(events):
        return io.BytesIO(("".join("data: " + json.dumps(event) + "\n\n" for event in events)
                           + "data: [DONE]\n\n").encode("utf-8"))

    def test_grouped_content_uses_reported_completion_tokens_for_both_models(self):
        for model in ("qwen3.8-27b", "qwen4-35b-a3b"):
            with self.subTest(model=model):
                probe = runner.load_probe_module(model)
                events = [
                    {"choices": [{"delta": {"role": "assistant"}}], "usage": None},
                    {"choices": [{"delta": {"content": "one two three"}}]},
                    {"choices": [{"delta": {"content": " four five six"}}]},
                    {"choices": [{"delta": {}, "finish_reason": "length"}]},
                    {"choices": [], "usage": {"completion_tokens": 6, "prompt_tokens": 120495}},
                ]
                with mock.patch.object(probe.urllib.request, "urlopen", return_value=self.sse(events)) as opener, \
                        mock.patch.object(probe.time, "perf_counter", side_effect=[100.0, 123.3, 125.3]):
                    result = probe.stream_chat("workload", 400, "http://127.0.0.1:8080")
                self.assertEqual(result[0], 6)
                self.assertAlmostEqual(result[1], 23.3)
                self.assertAlmostEqual(result[2], 3.0)  # 6 tokens / 2 seconds, not 2 chunks / 2 seconds
                self.assertEqual(result[3:], ("one two three four five six", 120495, 2))
                payload = json.loads(opener.call_args.args[0].data)
                self.assertTrue(payload["stream_options"]["include_usage"])
                self.assertIn("prompt_tokens 120495 | streamed_chunks 2", probe.format_measured_run(1, result))

    def test_missing_usage_never_falls_back_to_chunks(self):
        probe = runner.load_probe_module("qwen4-35b-a3b")
        events = [{"choices": [{"delta": {"content": "text"}}]}]
        with mock.patch.object(probe.urllib.request, "urlopen", return_value=self.sse(events)), \
                mock.patch.object(probe.time, "perf_counter", side_effect=[0.0, 1.0]):
            with self.assertRaisesRegex(RuntimeError, "Refusing to count streamed chunks"):
                probe.stream_chat("workload", 400, "http://127.0.0.1:8080")

    def test_single_content_event_is_not_a_measurable_decode_run(self):
        probe = runner.load_probe_module("qwen4-35b-a3b")
        with self.assertRaisesRegex(RuntimeError, "did not stream enough content"):
            probe.format_measured_run(1, (400, 20.0, 0.0, "text", 120495, 1))


if __name__ == "__main__":
    unittest.main()

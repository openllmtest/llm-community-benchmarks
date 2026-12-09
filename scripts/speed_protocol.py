"""Shared rules for the engine-neutral inference-speed protocol (v1.2)."""
import math
import statistics
import hashlib

VERSION = "1.2"
REQUEST_EXTRA_KEYS = {"temperature", "top_p", "top_k", "min_p", "presence_penalty", "frequency_penalty", "repetition_penalty", "seed", "chat_template_kwargs", "reasoning_effort", "cache_prompt"}
PINS = {"token_count_method": "usage.completion_tokens", "concurrent_requests": 1,
        "prompt_cache_disabled": True,
        "repetitions": 3, "generation_limit": 400}


def number(v):
    return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)


def prompt_hash(path):
    # Match the submitted user text, independent of CRLF/LF checkout and BOM.
    with open(path,encoding='utf-8-sig') as fh:return hashlib.sha256(fh.read().strip().encode('utf-8')).hexdigest()


def medians(runs):
    """Use measured client timings; native engine timing is optional/independent."""
    return {
        "token_generation_tps": round(statistics.median(r["decode_tps"] for r in runs), 3),
        "ttft_s": round(statistics.median(r["ttft_s"] for r in runs), 3),
        "prompt_tokens_actual": statistics.median(r["prompt_tokens"] for r in runs),
        "completion_tokens_actual": statistics.median(r["completion_tokens"] for r in runs),
        "prefill_tps_estimate": round(statistics.median(r["prompt_tokens"]/r["ttft_s"] for r in runs), 3),
    }


def peak_decode(runs):
    return round(max(r["decode_tps"] for r in runs), 3)


def validate(data, workloads, hashes=None):
    errors = []
    def require(condition, message):
        if not condition: errors.append(message)
    def nonempty(v): return isinstance(v, str) and bool(v.strip())
    s = data.get("settings") or {}; h = data.get("hardware") or {}; v = data.get("variant") or {}; t = data.get("tool") or {}
    if not all(isinstance(x, dict) for x in (s,h,v,t)):
        return ["settings, hardware, variant and tool must be objects"]
    for key, expected in PINS.items():
        require(type(s.get(key)) is type(expected) and s.get(key) == expected, f"settings.{key} must be {expected!r}")
    for key in ("engine", "speculation", "kv_cache_quant"):
        require(nonempty(s.get(key)), f"settings.{key} must describe the actual configuration")
    require(type(s.get('thinking_enabled')) is bool, 'settings.thinking_enabled must record actual thinking mode')
    require(nonempty(t.get("name")), "tool.name must identify the actual engine/probe")
    require(nonempty(t.get("version")), "tool.version must identify the actual engine build")
    for key in ("quantization", "repo_id", "file"):
        require(nonempty(v.get(key)), f"variant.{key} is required")
    for key in ("os", "driver"):
        require(nonempty(h.get(key)), f"hardware.{key} is required (use n/a or unknown if appropriate)")
    kind = h.get("memory_kind")
    require(kind in ("dedicated", "unified", "cpu"), "hardware.memory_kind must be dedicated, unified or cpu")
    if kind == "dedicated": require(number(h.get("vram_gb")) and h["vram_gb"] > 0, "dedicated memory requires hardware.vram_gb")
    if kind in ("unified", "cpu"): require(number(h.get("ram_gb")) and h["ram_gb"] > 0, "unified/CPU memory requires hardware.ram_gb")
    require(h.get("gpu") is None if kind == "cpu" else nonempty(h.get("gpu")), "hardware.gpu must identify the GPU (null for CPU only)")
    ctx = s.get("context_length"); require(type(ctx) is int and ctx > 0, "settings.context_length must be a positive integer")
    preset = s.get("prompt_preset"); require(isinstance(preset,str) and preset in workloads, "settings.prompt_preset must be a shared workload filename")
    if hashes and isinstance(preset,str) and preset in hashes:
        require(s.get('prompt_sha256')==hashes[preset], 'settings.prompt_sha256 must match the unchanged shared prompt')
    extras=s.get('request_extras',{})
    require(isinstance(extras,dict) and not set(extras)-REQUEST_EXTRA_KEYS,'request_extras may only contain recorded sampling/template/cache hints')
    if isinstance(extras,dict):
        require(extras.get('cache_prompt',False) is False,'request_extras.cache_prompt must not enable caching')
        template=extras.get('chat_template_kwargs',{})
        require(isinstance(template,dict),'chat_template_kwargs must be an object')
        if isinstance(template,dict) and 'enable_thinking' in template:require(template['enable_thinking'] is s.get('thinking_enabled'),'request_extras thinking hint conflicts with metadata')
    evidence = s.get("cache_evidence"); require(evidence in ("reported-zero", "server-config"), "settings.cache_evidence must be reported-zero or server-config")
    require(data.get("raw_output_file") == str(data.get("result_id")) + ".raw.txt", "raw_output_file must be the sibling <result_id>.raw.txt")
    runs = data.get("measurements")
    if not isinstance(runs,list) or len(runs)!=3: return errors+["measurements must contain exactly three measured requests"]
    fields = {"prompt_tokens","completion_tokens","ttft_s","decode_tps","cached_tokens","streamed_chunks"}
    for i,r in enumerate(runs,1):
        if not isinstance(r,dict) or set(r)!=fields:
            errors.append(f"measurement {i}: missing or unexpected fields"); continue
        for key,minval,maxval in [("prompt_tokens",1,None),("completion_tokens",1,400),("streamed_chunks",2,None)]:
            value=r[key]; require(type(value) is int and value>=minval and (maxval is None or value<=maxval), f"measurement {i}: invalid {key}")
        for key in ("ttft_s","decode_tps"):
            require(number(r[key]) and r[key]>0,f"measurement {i}: {key} must be finite and positive")
        cached=r["cached_tokens"]
        require((cached is None and evidence=='server-config') or (type(cached) is int and cached==0), f"measurement {i}: cache reuse or missing zero-cache evidence")
        if type(ctx) is int and type(r["prompt_tokens"]) is int and type(r["completion_tokens"]) is int:
            require(r["prompt_tokens"]+r["completion_tokens"]<=ctx, f"measurement {i}: reported tokens exceed configured context")
    if not errors:
        measured=medians(runs); m=data.get("metrics") or {}
        if not isinstance(m,dict):return errors+['metrics must be an object']
        for key,expected in measured.items():
            require(number(m.get(key)) and math.isclose(m[key],expected,abs_tol=.0015,rel_tol=0), f"metrics.{key} does not equal the median of the three measurements ({expected})")
        if 'peak_decode_tps' in m:
            expected = peak_decode(runs)
            require(number(m['peak_decode_tps']) and math.isclose(m['peak_decode_tps'], expected, abs_tol=.0015, rel_tol=0), f"metrics.peak_decode_tps does not equal the fastest measured repetition ({expected})")
    return errors

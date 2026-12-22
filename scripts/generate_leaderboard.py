#!/usr/bin/env python3
"""Generate LEADERBOARD.md from all committed result files.

Stdlib only. Deterministic output (no timestamps) so the file is stable:
the publish workflow re-runs this on every merge to main and commits it
only when the content actually changes.

Current inference-speed results are grouped by model in one table, with a
self-contained HTML filter/sort view. Compatible v1.1 runs remain
visible; v1.0 rows are archived because their chunk counts are not token rates. No active hardware tiers or forced
engine recipes. Existing result paths are preserved. Superseded rows are hidden.
Other benchmark types may retain their own configured presentation.

Usage:
  python scripts/generate_leaderboard.py                # writes ./LEADERBOARD.md
  python scripts/generate_leaderboard.py --root /path   # uses that repo root
  python scripts/generate_leaderboard.py -o out.md      # custom output path
"""

import argparse
import json
import math
import os
import re
import statistics
import sys
from html import escape
from itertools import groupby


def collect_results(root):
    """Return list of (results_dir, data) for every parsed result JSON file.

    Result files live at benchmarks/<type>/<model>/results[/<tier-or-unranked>]/*.json."""
    out = []
    bench_dir = os.path.join(root, "benchmarks")
    if not os.path.isdir(bench_dir):
        return out
    for dirpath, _dirnames, filenames in os.walk(bench_dir):
        parts = [p for p in dirpath.replace(os.sep, "/").split("/") if p]
        try:
            i = parts.index("benchmarks")
        except ValueError:
            continue
        seg = parts[i + 1:]
        # benchmarks/<type>/<model>/results or .../results/<band>
        if not (len(seg) in (3, 4) and seg[2] == "results"):
            continue
        for name in sorted(filenames):
            if not name.endswith(".json") or name.startswith("_"):
                continue
            fp = os.path.join(dirpath, name)
            try:
                with open(fp, "r", encoding="utf-8-sig") as fh:
                    out.append((dirpath, json.load(fh)))
            except (OSError, ValueError) as exc:
                print("error: %s: cannot parse JSON: %s" % (fp, exc), file=sys.stderr)
                sys.exit(2)
    return out


def load_config(root):
    cfg_path = os.path.join(root, "config", "benchmark_types.json")
    if not os.path.isfile(cfg_path):
        print("error: missing config/benchmark_types.json", file=sys.stderr)
        sys.exit(2)
    with open(cfg_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def folder_parts(results_dir):
    """Return (type_name, model_name) for a results/ dir, or (None, None)."""
    parts = [p for p in results_dir.replace(os.sep, "/").split("/") if p]
    try:
        i = parts.index("benchmarks")
        return parts[i + 1], parts[i + 2]
    except (ValueError, IndexError):
        return None, None


def is_rankable(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def fmt_num(v):
    return ("%g" % v) if is_rankable(v) else ""


def speed_cell(v):
    """Display throughput to at most two decimal places; raw evidence is unchanged."""
    return f"{v:.2f}".rstrip("0").rstrip(".") if is_rankable(v) and math.isfinite(v) else ""


def hardware_cell(h):
    gpu = h.get("gpu") or ""
    if gpu:
        return gpu
    cpu = h.get("cpu") or ""
    return "CPU only%s" % ((" (%s)" % cpu) if cpu else "")


def comment_cell(comment, limit=48):
    """Short one-line note for the table. GitHub squeezes the last column of a
    wide markdown table, so a long comment wraps one word per line and wrecks
    the row. Truncate on a word boundary; the full text stays in the JSON."""
    if not comment:
        return ""
    s = " ".join(str(comment).split())
    if len(s) <= limit:
        return s
    cut = s[:limit].rsplit(" ", 1)[0].rstrip(";,:-")
    if len(cut) < max(12, limit // 3):
        cut = s[:limit].rstrip()
    return cut + "…"


def md_escape(s):
    return str(s).replace("|", "\\|")


def html_escape(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def render_table(header, rows):
    """HTML table with nowrap cells so GitHub cannot collapse columns.

    Pipe tables on github.com wrap every cell to the container width; a long
    Comment then stacks one word per line. nowrap keeps a row on one line and
    the page scrolls horizontally instead."""
    out = ["<table>", "<thead><tr>"]
    for h in header:
        out.append("<th nowrap>%s</th>" % html_escape(h))
    out.extend(["</tr></thead>", "<tbody>"])
    n = len(header)
    for row in rows:
        cells = list(row) + [""] * (n - len(row))
        out.append("<tr>")
        for cell in cells[:n]:
            out.append("<td nowrap>%s</td>" % html_escape(cell))
        out.append("</tr>")
    out.extend(["</tbody></table>"])
    return out


def ctx_cell(d):
    s = d.get("settings") if isinstance(d.get("settings"), dict) else {}
    return fmt_num(s.get("context_length"))


def kv_cell(d):
    s = d.get("settings") if isinstance(d.get("settings"), dict) else {}
    v = s.get("kv_cache_quant")
    return str(v) if isinstance(v, str) and v else ""


def condition_key(e):
    """Identity of a run's conditions for upsert: same contributor + settings + variant."""
    d = e["data"]
    s = d.get("settings") if isinstance(d.get("settings"), dict) else {}
    v = d.get("variant") if isinstance(d.get("variant"), dict) else {}
    cond = json.dumps({"s": {k: s[k] for k in sorted(s)}, "file": v.get("file"),
                       "q": v.get("quantization"), "repo_id": v.get("repo_id"),
                       "shards": v.get("shards")}, sort_keys=True, default=str)
    return (str(d.get("contributor", "?")).lower(), cond)


def upsert(entries, keyfn):
    """One row per identity key; the latest run by (date, id) wins. Older files stay in results/."""
    best = {}
    for e in entries:
        k = keyfn(e)
        cur = best.get(k)
        if cur is None or ((e["data"].get("date") or "", e["id"]) > (cur["data"].get("date") or "", cur["id"])):
            best[k] = e
    return list(best.values())


# ------------------------------------------------------- tier conformance ----

def snap_vram_gb(gb):
    """Snap a framebuffer total up to the marketed VRAM class. Must stay in sync
    with setup.py / run_benchmark.py ('RTX 5090 (32 GB)' reports ~31.9 GB)."""
    ceiling = int(math.ceil(gb))
    if ceiling - gb <= 0.75:  # includes exact integers (no change)
        return ceiling
    return round(gb, 1)


def tier_of(vram, tiers):
    """Tier name for a VRAM size. Tiers pin a marketed VRAM value ('vram_gb'):
    snap to the marketed class first, then match exactly. A tier without a
    pinned value is open-ended and takes everything above the highest pin."""

    def pinned(t):
        v = t.get("vram_gb")
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    s = snap_vram_gb(vram)
    pins = [pinned(t) for t in tiers]
    names = [t["name"] for t, p in zip(tiers, pins) if p is not None]
    values = [p for p in pins if p is not None]
    opens = [t["name"] for t, p in zip(tiers, pins) if p is None]
    for name, value in zip(names, values):
        if s == value:
            return name
    if values and opens and s > max(values):
        return opens[-1]
    return None


def band_label(tier, tiers=None):
    """'32 GB' for a pinned tier; '>32 GB' (vs. the highest pin) for an open one."""
    v = tier.get("vram_gb")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "%d GB" % v
    pins = [x.get("vram_gb") for x in (tiers or [])
            if isinstance(x.get("vram_gb"), (int, float))]
    return ">%d GB" % max(pins) if pins else "any VRAM"


def conformance(data, model, tcfg):
    """(tier_name|None, reason): does this live entry exactly match one pinned
    tier recipe of its type? Reason is a short display string for the table."""
    tiers = tcfg.get("tiers") or []
    if not tiers:
        return None, ""  # untiered type; caller renders the flat fallback
    hardware = data.get("hardware") if isinstance(data.get("hardware"), dict) else {}
    vram = hardware.get("vram_gb")
    if not (is_rankable(vram) and vram > 0):
        return None, "no vram_gb recorded"
    band = tier_of(vram, tiers)
    if band is None:
        pins = sorted(t["vram_gb"] for t in tiers
                      if isinstance(t.get("vram_gb"), (int, float)))
        opens = [t["name"] for t in tiers if not isinstance(t.get("vram_gb"), (int, float))]
        shown = " / ".join("%d" % p for p in pins)
        tail = "; above %d ranks as '%s'" % (pins[-1], opens[0]) if (pins and opens) else ""
        return None, "VRAM %g GB matches no pinned tier (%s%s)" % (vram, shown, tail)
    model_cfg = (tcfg.get("models") or {}).get(model) or {}
    recipes = model_cfg.get("recipes") if isinstance(model_cfg, dict) else None
    if not isinstance(recipes, dict) or not recipes:
        return None, "no pinned recipe for this model yet"
    rec = recipes.get(band)
    if not isinstance(rec, dict):
        return None, "no pinned recipe for tier '%s'" % band
    settings = data.get("settings") if isinstance(data.get("settings"), dict) else {}
    variant = data.get("variant") if isinstance(data.get("variant"), dict) else {}
    problems = []
    for key in rec:
        got = variant.get(key) if key in ("file", "quantization", "repo_id", "shards") else settings.get(key)
        if got != rec[key]:
            shown = "missing" if got is None else repr(got)
            problems.append("%s=%s (pinned %r)" % (key, shown, rec[key]))
    if problems:
        return None, "%s: %s%s" % (band, ", ".join(problems[:2]),
                                   " …" if len(problems) > 2 else "")
    return band, ""


def norm_gpu(gpu):
    return re.sub(r"[^a-z0-9]", "", str(gpu or "").lower())


# ------------------------------------------------------------- rendering ----

def resolve_live(grouped):
    """Split grouped (type -> dir -> [entries]) into (live, dead) entries.

    An entry is "dead" when another entry in the same model's results tree
    (any tier subfolder) references it via 'supersedes'."""
    live, dead = [], []
    by_model = {}
    for tname in sorted(grouped):
        for dirpath in sorted(grouped[tname]):
            _t, model = folder_parts(dirpath)
            for e in grouped[tname][dirpath]:
                rec = dict(e)
                rec["_type"], rec["_model"] = tname, (model or "?")
                rec["_dir"] = dirpath
                by_model.setdefault((tname, model or "?"), []).append(rec)

    superseded_by = {}  # (type, model) -> {superseded id: replacing record}
    for key in sorted(by_model):
        repl = {}
        for r in by_model[key]:
            sup = (r["data"].get("supersedes") or "").strip()
            if sup:
                repl[sup] = r
        superseded_by[key] = repl

    for key in sorted(by_model):
        for rec in by_model[key]:
            r = superseded_by[key].get(rec["id"])
            if r is not None:
                rec["_replaced_by"] = r["id"]
                rec["_replaced_by_dir"] = r["_dir"]
                dead.append(rec)
            else:
                live.append(rec)
    return live, dead


def rank_key(e, primary):
    m = e["data"].get("metrics") or {}
    v = m.get(primary)
    return (0 if is_rankable(v) else 1, -(v if is_rankable(v) else 0.0),
            e["data"].get("date") or "9999", str(e["data"].get("contributor", "~")).lower())


def metric_defs(tcfg):
    return [m for m in tcfg.get("metrics", []) if isinstance(m, dict) and m.get("key")]


def flat_setting_cell(v):
    """One settings-column value for the untiered fallback table."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "on" if v else "off"
    if is_rankable(v):
        return "%g" % v
    return str(v)


STACK_HEADERS = ["Model", "Prefill est. t/s", "Decode t/s", "Peak decode t/s", "GPU", "Memory", "Engine", "Build", "GPU driver", "Quant", "Workload", "Input tokens", "Context", "KV", "Speculation", "TTFT s", "Output tokens", "Contributor", "Date", "Protocol", "Thinking", "Comment"]


def compact_hardware(h):
    """Short display labels; the result JSON retains all hardware details."""
    kind = h.get('memory_kind')
    if not kind and re.search(r'\bunified memory\b', h.get('gpu') or '', re.I):
        kind = 'unified'
    memory = h.get('ram_gb') if kind in ('unified', 'cpu') else h.get('vram_gb')
    if kind == 'unified' and not memory:
        memory = h.get('vram_gb')  # Legacy submissions reported shared capacity here.
    suffix = {'dedicated': 'ded.', 'unified': 'unif.', 'cpu': 'RAM'}.get(kind, '(?)')
    mem = (fmt_num(memory) + 'GB ' + suffix) if memory else '(?)'
    gpu = hardware_cell(h)
    gpu = re.sub(r'\bNVIDIA\s+(?:GeForce\s+)?(?=RTX\b|GTX\b|GB10\b)', '', gpu, flags=re.I)
    gpu = re.sub(r'\bGeForce\s+(?=RTX\b|GTX\b)', '', gpu, flags=re.I)
    gpu = re.sub(r'\bAMD\s+(?=Radeon\b)', '', gpu, flags=re.I)
    if memory and h.get('gpu'):
        gpu = re.sub(r'\s*\(\s*' + re.escape(fmt_num(memory)) + r'\s*GB(?:\s+unified memory)?\s*\)', '', gpu, flags=re.I)
    count = h.get('gpu_count', 1)
    if is_rankable(count) and count > 1 and not re.search(r'\b\d+\s*[x×]\s*', gpu):
        gpu = f'{count}x {gpu}'
    return gpu, mem


def peak_decode_cell(e):
    """Fastest full measured repetition, not a rolling burst or native rate."""
    d = e['data']
    if d.get('protocol_version') == '1.2':
        rates = [r.get('decode_tps') for r in d.get('measurements', [])]
        if len(rates) == 3 and all(is_rankable(v) and math.isfinite(v) and v > 0 for v in rates):
            return speed_cell(max(rates))
    elif d.get('protocol_version') == '1.1' and '_dir' in e:
        # v1.1 saved the three actual-token rates in the companion transcript.
        raw = d.get('raw_output_file')
        if not raw or os.path.basename(raw) != raw:
            return ''
        try:
            with open(os.path.join(e['_dir'], raw), encoding='utf-8-sig') as f:
                matches = re.findall(r'^run ([123])/3 \| tokens (\d+) \| TTFT [\d.]+ s \| decode (\d+(?:\.\d+)?) tok/s \| prompt_tokens \d+ \| streamed_chunks \d+\s*$', f.read(), re.M)
        except (OSError, UnicodeError):
            return ''
        if [m[0] for m in matches] == ['1', '2', '3'] and all(int(m[1]) > 0 for m in matches):
            rates = [float(m[2]) for m in matches]
            median = d.get('metrics', {}).get('token_generation_tps')
            if is_rankable(median) and math.isclose(statistics.median(rates), median, abs_tol=0.05, rel_tol=0):
                return speed_cell(max(rates))
    return ''


def stack_rows(entries, cfg):
    """One row per live actual run, independent of VRAM class or engine."""
    versions = {cfg.get("protocol_version"), *cfg.get("compatible_protocol_versions", [])}
    for e in entries:
        d=e['data'];e['_historical']=d.get('protocol_version') not in versions;e['_band']=None
    def key(e):
        d=e['data'];s=d.get('settings') or {};h=d.get('hardware') or {};m=d.get('metrics') or {}
        rate=m.get('token_generation_tps')
        ranked=is_rankable(rate)
        gpu,_=compact_hardware(h)
        return (
            d['model_family'].casefold(),
            not ranked,
            -rate if ranked else 0,
            gpu.casefold(),
            str(s.get('engine') or d.get('tool',{}).get('name','')).casefold(),
            str(h.get('driver','')),
            e['id'],
        )
    rows=[]
    for e in sorted((e for e in entries if not e['_historical']),key=key):
        d=e['data'];h=d.get('hardware') or {};s=d.get('settings') or {};m=d.get('metrics') or {};v=d.get('variant') or {};t=d.get('tool') or {}
        engine=s.get('engine') or ('llama.cpp' if 'llama' in t.get('name','').lower() else t.get('name','unknown').split(' + ')[0])
        gpu,mem=compact_hardware(h)
        preset=s.get('prompt_preset') or (f'Prompt_{s["prompt_tokens"]//1000}_000_tkn.txt' if isinstance(s.get('prompt_tokens'),int) else 'unknown')
        workload=next((f'{n//1000}K' for p,n in cfg.get('workloads',{}).items() if p==preset),preset)
        p=m.get('prompt_tokens_actual');ttft=m.get('ttft_s');estimate=m.get('prefill_tps_estimate')
        if estimate is None and is_rankable(p) and is_rankable(ttft) and ttft>0:estimate=p/ttft
        spec=s.get('speculation') or s.get('speculative_algorithm') or ('mtp' if s.get('mtp_enabled') is True else 'off' if s.get('mtp_enabled') is False else 'unknown')
        decode=m.get('token_generation_tps'); output=m.get('completion_tokens_actual'); comment=d.get('comment','') or ''
        values=[d.get('model_family',''),speed_cell(estimate),speed_cell(decode),peak_decode_cell(e),gpu,mem,engine,t.get('version','unknown'),h.get('driver','unknown'),v.get('quantization','unknown'),workload,fmt_num(p),ctx_cell(d),kv_cell(d),spec,fmt_num(ttft),fmt_num(output),d.get('contributor','?'),d.get('date',''),d.get('protocol_version',''),flat_setting_cell(s.get('thinking_enabled',False if d.get('protocol_version')=='1.1' else None)),comment]
        values=['no-data' if value is None or str(value).strip().lower() in ('','unknown') else value for value in values]
        # Unit-test records need not have an on-disk path.
        path=result_rel_path(e) if '_dir' in e else ''
        rows.append((values,path))
    return rows,sum(e['_historical'] for e in entries)


def stack_bodies(rows, *, interactive=False):
    """Keep the rows for one model in the same table body."""
    lines = []
    cell = '<td>' if interactive else '<td nowrap>'
    for model, group in groupby(rows, key=lambda row: row[0][0]):
        label = html_escape(model)
        lines.append(f'<tbody aria-label="{label}">')
        lines.append(f'<tr class="model-group"><th scope="rowgroup" colspan="{len(STACK_HEADERS)}">{label}</th></tr>')
        for values, path in group:
            lines.append('<tr>')
            for header, value in zip(STACK_HEADERS, values):
                if header == 'Comment' and not interactive:
                    value = comment_cell(value)
                rendered = html_escape(value)
                if header == 'Contributor' and path:
                    rendered = f'<a href="{html_escape(path)}">{rendered}</a>'
                lines.append(f'{cell}{rendered}</td>')
            lines.append('</tr>')
        lines.append('</tbody>')
    return lines


def stack_table(rows):
    head = [f'<th nowrap>{html_escape(header)}</th>' for header in STACK_HEADERS]
    return ['<table>', '<thead><tr>', *head, '</tr></thead>', *stack_bodies(rows), '</table>']


def render_type(tname, live_entries, config_entry):
    """Render one benchmark-type section. Returns (lines, warnings)."""
    lines = ["## %s" % (config_entry.get("title", tname) if config_entry else tname), ""]
    warnings = []

    if not config_entry:
        warnings.append(
            "benchmark type '%s' has results but no entry in config/benchmark_types.json: table skipped" % tname
        )
        lines += ["_No leaderboard configured for this type yet._", ""]
        return lines, warnings

    description = config_entry.get("description")
    if description:
        lines.append(description)
        lines.append("")

    if config_entry.get('flat_leaderboard'):
        rows,historical=stack_rows(live_entries,config_entry)
        lines.extend(['[Download/open the interactive leaderboard](LEADERBOARD.html) for sorting and filters. Filter by model and workload for like-for-like comparisons. Decode is the median; peak decode is the fastest full measured repetition, not an instantaneous burst. Prefill is estimated from input tokens / TTFT (legacy v1.1 uses the reported medians). Memory: ded. = dedicated, unif. = unified, (?) = unreported. Click a contributor to see the full result.',''])
        if historical:lines.extend([f'_{historical} historical result(s) are preserved in the repository but excluded: v1.0 counted stream chunks, not actual tokens. Missing metadata in comparable results is marked no-data._',''])
        lines.extend(stack_table(rows) if rows else ['_No comparable measurements yet._']);lines.append('')
        return lines,warnings

    tiers = [t for t in config_entry.get("tiers", []) if isinstance(t, dict) and t.get("name")]
    primary = config_entry.get("primary_metric", "")
    current_version = config_entry.get("protocol_version")

    # Keep older results for provenance and contributor points, but never show
    # their incompatible measurements on the current speed leaderboard.
    active_entries = []
    for e in live_entries:
        e["_historical"] = bool(current_version and e["data"].get("protocol_version") != current_version)
        if e["_historical"]:
            e["_band"], e["_reason"] = None, "historical protocol"
            continue
        band, reason = (None, "") if not tiers else conformance(e["data"], e["_model"], config_entry)
        e["_band"], e["_reason"] = band, reason
        active_entries.append(e)

    historical_count = len(live_entries) - len(active_entries)
    if historical_count:
        lines.append("_%d historical result(s) are preserved in their original [result files](benchmarks/%s/) but excluded from the current leaderboard because the protocols are not comparable._" % (historical_count, tname))
        lines.append("")

    configured_models = config_entry.get("models") or {}
    if not active_entries and not configured_models:
        lines.append("_No results yet. Be the first to submit one!_")
        lines.append("")
        return lines, warnings

    groups = {}
    for e in active_entries:
        version = e["data"].get("protocol_version") if current_version else None
        groups.setdefault((e["_model"], version), []).append(e)
    for model in configured_models:
        groups.setdefault((model, current_version), [])

    for model, version in sorted(groups, key=lambda k: (k[0], str(k[1]))):
        entries = groups[(model, version)]
        label = " / v%s" % version if version else ""
        mdefs = metric_defs(config_entry)
        ranked = [e for e in entries if tiers and e["_band"]]
        unranked = [e for e in entries if not (tiers and e["_band"])]

        if tiers:
            recipes = (configured_models.get(model) or {}).get("recipes") or {}
            for ti, t in enumerate(tiers):  # fixed config order; T1..Tn label the tables
                if model in configured_models and t["name"] not in recipes:
                    continue  # no ranked recipe for this model/tier yet
                rows = upsert([e for e in ranked if e["_band"] == t["name"]],
                              lambda e: str(e["data"].get("contributor", "?")).lower())
                rows = sorted(rows, key=lambda e: rank_key(e, primary))
                lines.append("### %s / T%d - %s (%s)%s" % (md_escape(model), ti + 1, md_escape(t["name"]), band_label(t, tiers), label))
                lines.append("")
                if not rows:
                    lines.append("_No ranked results in this tier yet._")
                    lines.append("")
                    continue
                header = ["#", "Quant", "Contributor", "Hardware"] + [m["header"] for m in mdefs] \
                    + ["Ctx", "KV", "Date", "Comment"]
                table_rows = []
                rank = 0
                for e in rows:
                    d = e["data"]
                    m = d.get("metrics") or {}
                    if is_rankable(m.get(primary)):
                        rank += 1
                    table_rows.append(
                        [str(rank) if is_rankable(m.get(primary)) else "",
                         (d.get("variant") or {}).get("quantization", ""),
                         d.get("contributor", "?"),
                         hardware_cell(d.get("hardware") or {})]
                        + [fmt_num(m.get(x["key"])) for x in mdefs]
                        + [ctx_cell(d), kv_cell(d), d.get("date", ""), comment_cell(d.get("comment"))]
                    )
                lines.extend(render_table(header, table_rows))
                lines.append("")

            if unranked:
                # Same columns as the ranked tier tables, nothing else: the section
                # title tells the story and no rank is assigned (empty "#" cell).
                rows = sorted(upsert(unranked, condition_key), key=lambda e: rank_key(e, primary))
                lines.append("### %s / unranked%s" % (md_escape(model), label))
                lines.append("")
                header = ["#", "Quant", "Contributor", "Hardware"] + [m["header"] for m in mdefs] \
                    + ["Ctx", "KV", "Date", "Comment"]
                table_rows = []
                for e in rows:
                    d = e["data"]
                    m = d.get("metrics") or {}
                    table_rows.append(
                        ["",
                         (d.get("variant") or {}).get("quantization", ""),
                         d.get("contributor", "?"),
                         hardware_cell(d.get("hardware") or {})]
                        + [fmt_num(m.get(x["key"])) for x in mdefs]
                        + [ctx_cell(d), kv_cell(d), d.get("date", ""), comment_cell(d.get("comment"))]
                    )
                lines.extend(render_table(header, table_rows))
                lines.append("")
        else:
            # flat fallback for types without tier definitions
            rows = sorted(upsert(entries, condition_key), key=lambda e: rank_key(e, primary))
            setting_defs = [s for s in config_entry.get("settings_columns", [])
                            if isinstance(s, dict) and s.get("key")]
            lines.append("### %s%s" % (md_escape(model), label))
            lines.append("")
            header = ["#", "Quant", "Contributor", "Hardware"] \
                + [s["header"] for s in setting_defs] + [m["header"] for m in mdefs] \
                + ["Date", "Comment"]
            table_rows = []
            rank = 0
            for e in rows:
                d = e["data"]
                m = d.get("metrics") or {}
                s = d.get("settings") if isinstance(d.get("settings"), dict) else {}
                if is_rankable(m.get(primary)):
                    rank += 1
                table_rows.append(
                    [str(rank) if is_rankable(m.get(primary)) else "",
                     (d.get("variant") or {}).get("quantization", ""),
                     d.get("contributor", "?"),
                     hardware_cell(d.get("hardware") or {})]
                    + [flat_setting_cell(s.get(x["key"])) for x in setting_defs]
                    + [fmt_num(m.get(x["key"])) for x in mdefs]
                    + [d.get("date", ""), comment_cell(d.get("comment"))]
                )
            lines.extend(render_table(header, table_rows))
            lines.append("")

    return lines, warnings


def result_rel_path(rec):
    """Repo-relative path of a record's file, built from the folder it lives in."""
    parts = [p for p in rec["_dir"].replace(os.sep, "/").split("/") if p]
    try:
        i = parts.index("benchmarks")
    except ValueError:
        return "results/" + rec["id"] + ".json"
    return "/".join(parts[i:] + [rec["id"] + ".json"])


def render_superseded(dead):
    if not dead:
        return []
    lines = ["**Superseded** (excluded from ranking):"]
    for e in sorted(dead, key=lambda x: (x["_type"], x["_model"], x["id"])):
        repl_dir = {"_dir": e.get("_replaced_by_dir", e["_dir"]), "id": e["_replaced_by"]}
        lines.append("- ~~%s~~ - replaced by [%s](%s)" % (e["id"], e["_replaced_by"], result_rel_path(repl_dir)))
    lines.append("")
    return lines


def scoring_block(config):
    """(per_result_points, first_gpu_bonus) from the first configured block."""
    for tcfg in config.values():
        sc = (tcfg or {}).get("top_contributors") if isinstance(tcfg, dict) else None
        if isinstance(sc, dict):
            return sc.get("per_result_points", 1), sc.get("first_gpu_bonus", 0)
    return 1, 2


def render_top_contributors(live, config):
    """Score live results and render the Top contributors section."""
    per_result, first_gpu_bonus = scoring_block(config)
    tiers = next(((tcfg or {}).get("tiers") for tcfg in config.values() if (tcfg or {}).get("tiers")), None)

    points, counts, names, gpus_per_contrib = {}, {}, {}, {}
    seen_gpu_band = set()
    ordered = sorted(live, key=lambda e: (e["data"].get("date") or "", e["id"]))
    for e in ordered:
        d = e["data"]
        c = str(d.get("contributor", "?")).lower()
        names.setdefault(c, str(d.get("contributor", "?")))  # display casing; c is the match key
        points[c] = points.get(c, 0) + per_result
        counts[c] = counts.get(c, 0) + 1
        gpu = norm_gpu((d.get("hardware") or {}).get("gpu"))
        if gpu:
            gpus_per_contrib.setdefault(c, set()).add(gpu)
        vram = (d.get("hardware") or {}).get("vram_gb")
        band = tier_of(vram, tiers) if is_rankable(vram) and vram > 0 else None
        if first_gpu_bonus and band and gpu and (band, gpu) not in seen_gpu_band:
            seen_gpu_band.add((band, gpu))
            points[c] += first_gpu_bonus

    lines = ["## Top contributors", ""]
    rule_bits = ["%d pt per live result" % per_result]
    if first_gpu_bonus:
        rule_bits.append("+%d one-time for the first submission on a given GPU within a tier (VRAM pin)" % first_gpu_bonus)
    lines.append(" · ".join(rule_bits) + "; superseded results score no points.")
    lines.append("")
    header = ["#", "Contributor", "Points", "Results", "Unique GPUs"]
    table_rows = []
    for i, c in enumerate(sorted(points, key=lambda k: (-points[k], -counts.get(k, 0), k)), start=1):
        table_rows.append(
            [str(i), names[c], str(points[c]), str(counts.get(c, 0)),
             str(len(gpus_per_contrib.get(c, ())))]
        )
    lines.extend(render_table(header, table_rows))
    lines.append("")
    return lines


def render(config, root):
    collected = collect_results(root)

    grouped = {}
    for dirpath, data in collected:
        tname, _model = folder_parts(dirpath)
        if not tname:
            continue  # malformed layout; validator reports it separately
        rid = data.get("result_id") or os.path.basename(dirpath)
        grouped.setdefault(tname, {}).setdefault(dirpath, []).append({"id": rid, "data": data})

    live, dead = resolve_live(grouped)

    header = [
        "# LLM Community Benchmarks: Leaderboard",
        "",
        "Community-contributed results for local LLM inference. Every row is a single run "
        "submitted via pull request; this file is regenerated automatically on merge.",
        "",
        "All comparable runs appear together, ordered by median generation speed. Model and workload filters are essential for like-for-like comparisons. Superseded files remain in history.",
        "",
        'Want to add your hardware? Read [CONTRIBUTING.md](CONTRIBUTING.md).',
        "",
    ]

    body = []
    warnings = []
    for tname in sorted(grouped):
        entries = [e for e in live if e["_type"] == tname]
        lines, warns = render_type(tname, entries, config.get(tname))
        body.extend(lines)
        warnings.extend(warns)

    # configured types that have no results yet still get a section
    for tname in sorted(set(config) - set(grouped)):
        lines, warns = render_type(tname, [], config[tname])
        body.extend(lines)
        warnings.extend(warns)

    body.extend(render_superseded(dead))

    if live and not any(c.get('flat_leaderboard') for c in config.values()):
        body.extend(render_top_contributors(live, config))

    historical = sum(1 for e in live if e.get("_historical"))
    ranked = sum(1 for e in live if e.get("_band") and not e.get("_historical"))
    contributors = {str(e["data"].get("contributor", "?")).lower() for e in live}
    footer = [
        "---",
        "",
        "_%d live result(s) (%d tier-ranked, %d comparable without tiers, %d historical), %d contributor(s). Generated automatically by "
        "`scripts/generate_leaderboard.py`. Do not edit this file directly._"
        % (len(live), ranked, len(live) - ranked - historical, historical, len(contributors)),
    ]
    if any(c.get('flat_leaderboard') for c in config.values()):
        footer=['---','',f'_{len(live)-historical} comparable result(s), {historical} historical result(s), {len(contributors)} contributor(s). Generated automatically by `scripts/generate_leaderboard.py`._']

    text = "\n".join(header + body + footer) + "\n"

    # Same sections for the README's Leaderboard section: one heading level deeper
    # so they nest under '## Leaderboard' (tier sub-tables keep their relative levels).
    embed = ["#" + line if line.startswith("#") else line for line in body]

    if warnings:
        print("Leaderboard warnings:", file=sys.stderr)
        for w in warnings:
            print("  ! " + w, file=sys.stderr)
    return text, embed, bool(warnings)


def render_html(config, root):
    """Self-contained, offline sortable/filterable view of the same table."""
    grouped={}
    for path,d in collect_results(root):
        t,_=folder_parts(path)
        if t:grouped.setdefault(t,{}).setdefault(path,[]).append({'id':d['result_id'],'data':d})
    live,_=resolve_live(grouped)
    cfg=config['inference-speed'];rows,historical=stack_rows([e for e in live if e['_type']=='inference-speed'],cfg)
    numeric_headers = {'Decode t/s', 'Peak decode t/s', 'Prefill est. t/s', 'TTFT s', 'Input tokens', 'Output tokens', 'Context'}
    head=''.join(f'<th><button data-col="{i}" data-numeric="{int(h in numeric_headers)}">{escape(h)}</button></th>' for i,h in enumerate(STACK_HEADERS))
    body = ''.join(stack_bodies(rows, interactive=True))
    filters=''.join(f'<label>{escape(STACK_HEADERS[i])}<select data-filter="{i}"><option value="">All</option></select></label>' for i in (STACK_HEADERS.index(h) for h in ('Model','GPU','Memory','Engine','Build','GPU driver','Quant','Workload','Speculation','Thinking')))
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LLM Community Benchmarks</title>
<style>body{font:15px system-ui,sans-serif;background:#f4f6f8;color:#152235;margin:0;padding:28px}h1{margin:0 0 10px}p{max-width:1000px;line-height:1.5}.filters{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}label{display:flex;flex-direction:column;font-size:12px;font-weight:650;gap:5px}select,input,button{font:inherit;padding:7px 10px;border:1px solid #c8d1dd;border-radius:5px;background:white;color:#152235}button{cursor:pointer}button:hover{background:#eaf1fa}.wrap{overflow:auto;background:white;border:1px solid #d5dde7;border-radius:8px}table{border-collapse:collapse;white-space:nowrap;width:100%;font-variant-numeric:tabular-nums}td,th{padding:10px 12px;text-align:left;border-bottom:1px solid #e7ebf0}thead th{background:#edf2f7;position:sticky;top:0}.model-group th{background:#e3edf6;border-top:2px solid #ccdbea}th button{background:transparent;border:none;font-weight:700;font-size:13px;padding:0}tr:hover td{background:#f3f7fc}td:nth-child(3){font-weight:750;color:#086f65}a{color:#075f9d}#count{color:#526373}</style></head><body>
<h1>LLM Community Benchmarks</h1><p>Each model has its own group. Runs are ordered by median decode speed from highest to lowest, with GPU name breaking ties. Click a column to sort the runs within each group. Choose the same model and workload for comparable speed. No hardware tiers or forced runtimes. Prefill is an estimate including request overhead; peak decode is the fastest complete repetition, not an instantaneous burst. Memory: ded. = dedicated, unif. = unified, (?) = unreported.</p>
<div class="filters">'''+filters+'''<label>Search<input id="search" type="search" placeholder="Any text"></label><button id="reset">Reset filters</button></div><p id="count"></p><div class="wrap"><table id="board"><thead><tr>'''+head+'''</tr></thead>'''+body+'''</table></div><p>'''+str(historical)+''' historical results archived and excluded (v1.0 counted stream chunks, not tokens). Missing metadata is marked no-data. Result links open original JSON; raw evidence is alongside it.</p>
<script>
(() => {
    const table = document.querySelector('#board');
    const groups = [...table.tBodies].map(body => ({body, rows: [...body.rows].slice(1)}));
    const rows = groups.flatMap(group => group.rows);
    const selects = [...document.querySelectorAll('[data-filter]')];
    const search = document.querySelector('#search');
    const text = (row, column) => row.cells[column].textContent;
    for (const select of selects) {
        const values = new Set(rows.map(row => text(row, +select.dataset.filter)));
        for (const value of [...values].sort()) {
            if (!value) continue;
            const option = document.createElement('option');
            option.value = value;
            option.textContent = value;
            select.append(option);
        }
    }

    function filter() {
        const query = search.value.toLowerCase();
        let visible = 0;
        for (const group of groups) {
            let groupVisible = 0;
            for (const row of group.rows) {
                const matchesFilters = selects.every(select =>
                    !select.value || text(row, +select.dataset.filter) === select.value);
                row.hidden = !matchesFilters || !row.textContent.toLowerCase().includes(query);
                if (!row.hidden) groupVisible++;
            }
            group.body.hidden = groupVisible === 0;
            visible += groupVisible;
        }
        document.querySelector('#count').textContent = visible + ' of ' + rows.length + ' results';
    }

    let activeColumn = null;
    let descending = false;
    let modelsDescending = false;
    const missingNumber = value => value === '' || !Number.isFinite(Number(value));
    for (const button of document.querySelectorAll('[data-col]')) {
        button.onclick = () => {
            const column = +button.dataset.col;
            if (column === 0) {
                modelsDescending = !modelsDescending;
                const ordered = modelsDescending ? [...groups].reverse() : groups;
                table.append(...ordered.map(group => group.body));
                return;
            }
            const numeric = button.dataset.numeric === '1';
            descending = column === activeColumn ? !descending : numeric;
            activeColumn = column;
            const direction = descending ? -1 : 1;
            const compare = (a, b) => {
                const x = text(a, column);
                const y = text(b, column);
                if (!numeric) return direction * x.localeCompare(y);
                const missingX = missingNumber(x);
                const missingY = missingNumber(y);
                if (missingX || missingY) return Number(missingX) - Number(missingY);
                return direction * (Number(x) - Number(y));
            };
            for (const group of groups) {
                group.body.append(...[...group.rows].sort(compare));
            }
        };
    }
    selects.forEach(select => select.onchange = filter);
    search.oninput = filter;
    document.querySelector('#reset').onclick = () => {
        selects.forEach(select => select.value = '');
        search.value = '';
        activeColumn = null;
        modelsDescending = false;
        for (const group of groups) group.body.append(...group.rows);
        table.append(...groups.map(group => group.body));
        filter();
    };
    filter();
})();
</script></body></html>\n'''


README_BEGIN = "<!-- leaderboard:begin -->"
README_END = "<!-- leaderboard:end -->"


def update_readme_section(readme_path, body_lines):
    """Replace the lines between the leaderboard marker comments with body_lines.

    Returns True when the file content changed and was rewritten. Missing markers
    only print a warning (never fail CI): this is a cosmetic sync, not validation."""
    try:
        with open(readme_path, "r", encoding="utf-8") as fh:
            original = fh.read()
    except OSError as exc:
        print("warning: cannot read %s (%s); README leaderboard section left untouched"
              % (readme_path, exc), file=sys.stderr)
        return False
    lines = original.splitlines()
    try:
        bi = next(i for i, l in enumerate(lines) if l.strip() == README_BEGIN)
        ei = next(i for i, l in enumerate(lines[bi + 1:]) if l.strip() == README_END) + bi + 1
    except StopIteration:
        print("warning: leaderboard marker comments not found in %s; section left untouched"
              % readme_path, file=sys.stderr)
        return False
    # Replace the lines strictly BETWEEN the markers; both markers are preserved.
    new_text = "\n".join(lines[:bi + 1] + body_lines + lines[ei:]) + "\n"
    if new_text == original:
        return False
    with open(readme_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new_text)
    return True


def disk_types(root):
    bench_dir = os.path.join(root, "benchmarks")
    if not os.path.isdir(bench_dir):
        return set()
    return {d for d in os.listdir(bench_dir)
            if os.path.isdir(os.path.join(bench_dir, d)) and not d.startswith("_")}


def _safe_streams():
    # Same guard as validate_results.py: don't crash on cp1252 consoles if any
    # warning text carries characters the codepage cannot encode.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


def main(argv=None):
    _safe_streams()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".", help="repository root (default: current directory)")
    ap.add_argument("-o", "--output", default=None, help="output path (default: <root>/LEADERBOARD.md)")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    out_path = args.output or os.path.join(root, "LEADERBOARD.md")
    config = load_config(root)
    text, embed, had_warnings = render(config, root)

    unknown = disk_types(root) - set(config.keys())
    if unknown:
        print("error: benchmark type(s) missing from config/benchmark_types.json: %s"
              % ", ".join(sorted(unknown)), file=sys.stderr)

    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("Wrote %s" % out_path)

    # The README section is a by-product of the publish flow only; '-o' runs (e.g. CI
    # previews into /tmp) must never touch it.
    if args.output is None and update_readme_section(os.path.join(root, "README.md"), embed):
        print("Updated the Leaderboard section of README.md")
    if args.output is None and config.get('inference-speed',{}).get('flat_leaderboard'):
        with open(os.path.join(root,'LEADERBOARD.html'),'w',encoding='utf-8',newline='\n') as fh:
            fh.write(render_html(config,root))

    return 2 if (had_warnings or unknown) else 0


if __name__ == "__main__":
    sys.exit(main())

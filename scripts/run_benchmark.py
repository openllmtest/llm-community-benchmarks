#!/usr/bin/env python3
"""Benchmark an explicitly chosen, already-running local OpenAI-compatible engine.

This client never starts, stops, downloads or configures an inference server.
Use only an isolated benchmark instance; never point it at a live shared service.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import secrets
import time
import urllib.request
import urllib.error
from urllib.parse import urlsplit

import speed_protocol as protocol
import validate_results as validator

ROOT = Path(__file__).resolve().parents[1]
PRESETS = ROOT / 'benchmarks/inference-speed/test-data'


def stream_chat(url, model, prompt, limit, key=None, opener=None, clock=None, extras=None, measured=True):
    opener = opener or urllib.request.urlopen
    clock = clock or time.perf_counter
    extras = extras or {}
    if not isinstance(extras,dict) or set(extras)-protocol.REQUEST_EXTRA_KEYS:
        raise ValueError('Request extras cannot override the benchmark request or request multiple outputs')
    body = {**extras,'model':model,'messages':[{'role':'user','content':prompt}], 'max_tokens':limit,
            'stream':True,'stream_options':{'include_usage':True}}
    headers={'Content-Type':'application/json'}
    if key: headers['Authorization']='Bearer '+key
    req=urllib.request.Request(url.rstrip('/')+'/chat/completions',json.dumps(body).encode(),headers)
    start=clock();first=last=None;usage=None;timings=None;chunks=0;events=[];answer=[]
    with opener(req, timeout=14400) as response:
        for raw in response:
            line=raw.decode('utf-8','replace').strip();events.append(line)
            if not line.startswith('data: ') or line=='data: [DONE]':continue
            e=json.loads(line[6:])
            if e.get('error'):raise RuntimeError(f'Server streaming error: {e["error"]}')
            if isinstance(e.get('usage'),dict):usage=e['usage']
            if isinstance(e.get('timings'),dict):timings=e['timings']
            for ch in e.get('choices') or []:
                if ch.get('index',0)!=0:raise RuntimeError('Multiple generated choices are not allowed')
                d=ch.get('delta') or {}
                content=d.get('content') or d.get('reasoning_content')
                if content:
                    now=clock();first=now if first is None else first;last=now;chunks+=1;answer.append(str(content))
    if not measured:return None,events,timings
    if not usage or type(usage.get('completion_tokens')) is not int or type(usage.get('prompt_tokens')) is not int:
        raise RuntimeError('Missing server-reported token usage; refusing to count SSE chunks')
    if usage['completion_tokens']<=0 or usage['completion_tokens']>limit or usage['prompt_tokens']<=0 or first is None or last is None or last<=first or chunks<2:
        raise RuntimeError('Invalid token usage or insufficient streamed content')
    cached=(usage.get('prompt_tokens_details') or {}).get('cached_tokens')
    if cached is not None and (type(cached) is not int or cached!=0):raise RuntimeError('Prompt cache was reused; disable it server-side')
    if protocol.number((timings or {}).get('cache_n')) and timings['cache_n']>0:raise RuntimeError('Native engine timing reports prompt cache reuse')
    rec={'prompt_tokens':usage['prompt_tokens'],'completion_tokens':usage['completion_tokens'],'ttft_s':first-start,
         'decode_tps':usage['completion_tokens']/(last-first),'cached_tokens':cached,'streamed_chunks':chunks}
    return rec, events, timings


def prepare(meta, preset, workload_names):
    if preset not in workload_names:raise ValueError('Unknown shared workload preset')
    if not isinstance(meta,dict):raise ValueError('Metadata must be a JSON object')
    d=json.loads(json.dumps(meta)); d['benchmark_type']='inference-speed';d['protocol_version']=protocol.VERSION
    d['date']=datetime.date.today().isoformat()
    contributor=d.get('contributor');model=d.get('model_family')
    if not isinstance(contributor,str) or not isinstance(model,str) or not validator.USER_RE.fullmatch(contributor) or not validator.MODEL_RE.fullmatch(model):
        raise ValueError('Invalid contributor or canonical model family')
    if contributor.lower()=='your-github-name':raise ValueError('Replace the example contributor with your actual GitHub handle')
    d['result_id']=f'{d["date"]}-{d["contributor"].lower()}-{d["model_family"]}-{secrets.token_hex(3)}'
    d['raw_output_file']=d['result_id']+'.raw.txt';s=d.setdefault('settings',{})
    if not isinstance(s,dict):raise ValueError('Metadata settings must be a JSON object')
    for k,v in protocol.PINS.items():
        if k in s and (type(s[k]) is not type(v) or s[k]!=v):raise ValueError(f'Metadata conflicts with protocol: {k}')
        s[k]=v
    s['prompt_preset']=preset;s['prompt_tokens']=workload_names[preset]
    s['prompt_sha256']=protocol.prompt_hash(PRESETS/preset)
    s.setdefault('cache_evidence','server-config')
    # Check every non-timing field before an expensive request. Synthetic placeholders
    # never get saved; real measurements replace them before writing any result.
    placeholder={'prompt_tokens':1,'completion_tokens':2,'ttft_s':1.0,'decode_tps':2.0,'cached_tokens':0,'streamed_chunks':2}
    d['measurements']=[placeholder.copy() for _ in range(3)];d['metrics']=protocol.medians(d['measurements'])
    errors=protocol.validate(d,workload_names)
    if errors:raise ValueError('; '.join(errors))
    return d


def run(args):
    cfg=json.loads((ROOT/'config/benchmark_types.json').read_text(encoding='utf8'))['inference-speed'];workloads=cfg['workloads']
    meta=json.loads(Path(args.metadata).read_text(encoding='utf-8-sig'))
    d=prepare(meta,args.preset,workloads)
    if d['settings']['prompt_sha256']!=cfg['workload_hashes'][args.preset]:raise ValueError('Shared prompt differs from the protocol hash')
    check_only=getattr(args,'check_only',False)
    if not check_only and not args.confirm_isolated:raise ValueError('Use --confirm-isolated only after verifying that the instance is dedicated to this benchmark and prompt caching is disabled')
    server_log=Path(args.server_log).read_text(encoding='utf-8-sig',errors='replace')
    if not server_log.strip():raise ValueError('Provide a nonempty sanitized server launch/config log')
    prompt=(PRESETS/args.preset).read_text(encoding='utf-8-sig').strip()
    key=os.environ.get(args.api_key_env) if args.api_key_env else None
    if args.api_key_env and not key:raise ValueError('Requested API-key environment variable is empty')
    base=args.url.rstrip('/')
    endpoint=urlsplit(base)
    if endpoint.scheme not in ('http','https') or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment or endpoint.path.endswith('/chat/completions'):
        raise ValueError('Provide an HTTP(S) API base URL, without credentials, query or /chat/completions')
    if not args.model_id.strip():raise ValueError('Server model alias cannot be empty')
    nominal=workloads[args.preset];ctx=d['settings']['context_length']
    print(f'Workload: {nominal:,} nominal input tokens; configured context: {ctx:,}; output budget: {protocol.PINS["generation_limit"]}')
    if ctx < nominal+protocol.PINS['generation_limit']:
        print('Warning: nominal workload plus output exceeds your declared context. Choose a smaller preset unless your tokenizer fits it without truncation.')
    if check_only:
        print('Preflight OK: metadata, workload hash and configuration log checked. No endpoint contacted or results written.')
        return None
    # An auth key is never serialized, printed or included in raw evidence.
    print(f'Benchmarking {d["model_family"]} on explicitly selected endpoint; {args.preset}')
    raw=['Engine configuration/startup evidence (contributor-supplied, redact credentials and personal paths):',server_log,'','Warmup SSE:']
    extras=d['settings'].get('request_extras',{})
    _, events, _=stream_chat(base,args.model_id,'warm up',40,key,extras=extras,measured=False);raw.extend(events)
    runs=[];native=[]
    for i in range(1,protocol.PINS['repetitions']+1):
        r,events,timing=stream_chat(base,args.model_id,prompt,protocol.PINS['generation_limit'],key,extras=extras)
        if r['prompt_tokens']+r['completion_tokens']>ctx:raise RuntimeError('Reported usage exceeds configured context; check metadata and select a fitting workload')
        runs.append(r);native.append(timing)
        print(f'Run {i}/3: {r["prompt_tokens"]} input, {r["completion_tokens"]} output, {r["decode_tps"]:.3f} t/s, {r["ttft_s"]:.3f}s TTFT, cached={r["cached_tokens"]}')
        raw.extend([f'\nRun {i} measurement: '+json.dumps(r), 'SSE:']+events)
    d['measurements']=runs; d['metrics']=protocol.medians(runs)
    d['metrics']['peak_decode_tps']=protocol.peak_decode(runs)
    d['settings']['cache_evidence']='reported-zero' if all(r['cached_tokens']==0 for r in runs) else 'server-config'
    for field,out in [('prompt_per_second','native_prefill_tps'),('predicted_per_second','native_decode_tps')]:
        vals=[(t or {}).get(field) for t in native]
        if all(protocol.number(v) and v>0 for v in vals):
            import statistics
            d['metrics'][out]=round(statistics.median(vals),3)
    errors=protocol.validate(d,workloads)
    if errors:raise ValueError('; '.join(errors))
    out=ROOT/'benchmarks/inference-speed'/d['model_family']/'results';out.mkdir(parents=True,exist_ok=True)
    jf=out/(d['result_id']+'.json');rf=out/d['raw_output_file']
    if jf.exists() or rf.exists():raise RuntimeError('Result ID collision')
    raw.append('\nMedians: '+json.dumps(d['metrics']))
    rf.write_text('\n'.join(raw)+'\n',encoding='utf8');jf.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    errs,_=validator.validate_file(str(jf));req,_=validator.check_type_requirements(d,str(jf),validator.load_type_requirements(str(ROOT)))
    if errs or req:
        jf.unlink();rf.unlink();raise ValueError('; '.join(errs+req))
    print('Wrote',jf.relative_to(ROOT),'and',rf.name);print(json.dumps(d['metrics'],indent=2))
    return d


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--url',required=True,help='OpenAI-compatible base URL including /v1 (dedicated benchmark server)');p.add_argument('--model-id',required=True,help='Model alias supplied to the server');p.add_argument('--metadata',required=True,help='Actual engine/hardware/model/settings JSON');p.add_argument('--preset',required=True,help='Shared prompt filename');p.add_argument('--server-log',required=True,help='Sanitized actual server configuration or launch log');p.add_argument('--api-key-env',help='Optional name of an environment variable holding the API key');p.add_argument('--confirm-isolated',action='store_true',help='Confirm dedicated server, no other inference work, cache disabled');p.add_argument('--check-only',action='store_true',help='Validate local inputs and show workload fit without connecting or writing results');a=p.parse_args(argv)
    try:run(a);return 0
    except (ValueError,RuntimeError,OSError) as e:print('Benchmark failed:',e);return 1

if __name__=='__main__':raise SystemExit(main())

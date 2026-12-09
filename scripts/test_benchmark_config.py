"""Offline regression tests for the engine-neutral protocol. No live API or GPU use."""
import argparse
import copy
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import generate_leaderboard as board
import run_benchmark as runner
import speed_protocol as protocol
import validate_results as validator

ROOT=Path(__file__).resolve().parents[1]
CFG=board.load_config(str(ROOT))['inference-speed']
PRESET='Prompt_120_000_tkn.txt'


def fixture():
    d=json.loads((ROOT/'benchmarks/inference-speed/metadata.example.json').read_text(encoding='utf-8-sig'))
    d['contributor']='Tester';d=runner.prepare(d,PRESET,CFG['workloads']);d['settings']['context_length']=240000;d['settings']['cache_evidence']='reported-zero'
    d['measurements']=[{'prompt_tokens':120496,'completion_tokens':400,'ttft_s':t,'decode_tps':v,'cached_tokens':0,'streamed_chunks':200} for t,v in [(4.8,440),(5.0,420),(4.9,430)]]
    d['metrics']=protocol.medians(d['measurements']);return d


class ProtocolTests(unittest.TestCase):
    def assert_valid(self,d):self.assertEqual(protocol.validate(d,CFG['workloads'],CFG['workload_hashes']),[])
    def test_optional_peak_matches_fastest_repetition(self):
        d=fixture();self.assert_valid(d)
        self.assertEqual(protocol.peak_decode(d['measurements']),440)
        d['metrics']['peak_decode_tps']=440;self.assert_valid(d)
        d['metrics']['peak_decode_tps']=1103
        self.assertTrue(any('peak_decode_tps' in e for e in protocol.validate(d,CFG['workloads'])))
    def test_arbitrary_engine_and_unified_memory(self):
        d=fixture();self.assert_valid(d);d['settings'].update(engine='vllm',speculation='eagle',thinking_enabled=True,request_extras={});d['tool']['version']='custom-build';d['variant'].update(quantization='FP8',repo_id='custom/model',file='model.safetensors');d['hardware']={'gpu':'GB10','memory_kind':'unified','ram_gb':128,'driver':'unknown','os':'Linux'};self.assert_valid(d)
    def test_cpu_only(self):
        d=fixture();d['hardware']={'gpu':None,'memory_kind':'cpu','ram_gb':64,'driver':'n/a','os':'Linux'};self.assert_valid(d)
    def test_cache_reuse_rejected_and_missing_counter_explicit(self):
        d=fixture();d['measurements'][0]['cached_tokens']=1;self.assertTrue(protocol.validate(d,CFG['workloads']))
        d['measurements'][0]['cached_tokens']=None;self.assertTrue(protocol.validate(d,CFG['workloads']));d['settings']['cache_evidence']='server-config';self.assert_valid(d)
    def test_false_medians_context_and_output_rejected(self):
        for change in ('median','context','output','runs','nan','hash','extra'):
            d=fixture()
            if change=='median':d['metrics']['token_generation_tps']=900
            elif change=='context':d['settings']['context_length']=120000
            elif change=='output':d['measurements'][0]['completion_tokens']=401
            elif change=='runs':d['measurements'].pop()
            elif change=='nan':d['measurements'][0]['decode_tps']=float('nan')
            elif change=='hash':d['settings']['prompt_sha256']='bad'
            elif change=='extra':d['settings']['request_extras']={'max_tokens':100}
            with self.subTest(change=change):self.assertTrue(protocol.validate(d,CFG['workloads'],CFG['workload_hashes']))
    def test_pins_all_workload_files(self):
        for name,digest in CFG['workload_hashes'].items():self.assertEqual(protocol.prompt_hash(runner.PRESETS/name),digest)
    def test_no_tiers_and_new_flat_path(self):
        d=fixture();req=validator.load_type_requirements(str(ROOT));path=ROOT/'benchmarks/inference-speed'/d['model_family']/'results'/f'{d["result_id"]}.json';self.assertFalse(validator.check_type_requirements(d,str(path),req)[0]);self.assertTrue(validator.check_type_requirements(d,str(path.parent/'high-end'/path.name),req)[0])
    def test_real_legacy_files_immutable_and_valid(self):
        req=validator.load_type_requirements(str(ROOT));old=[]
        for f,kind in validator.result_files(str(ROOT)):
            errs,d=validator.validate_file(f);self.assertFalse(errs,f);self.assertFalse(validator.check_type_requirements(d,f,req)[0],f)
            if kind=='results' and d['protocol_version']=='1.1':old.append(Path(f))
        self.assertTrue(old);rel=old[0].relative_to(ROOT).as_posix();errs,_,_=validator.check_additions('M\t'+rel+'\n',str(ROOT),req);self.assertTrue(any('immutable' in e for e in errs));errs,_,_=validator.check_additions('A\t'+rel+'\n',str(ROOT),req);self.assertTrue(any('new submissions' in e for e in errs))
    def test_saved_basalt_receipts_match_actual_sse_usage(self):
        suffixes=('dflash2-b370db','max-120000-abc042','max-250000-be1db8','mtp-8cfe2a','off-a284a2')
        paths=[ROOT/'benchmarks/inference-speed/qwen4-35b-a3b/results'/f'2026-12-08-tensornom4d-qwen4-35b-a3b-basalt-{suffix}.json' for suffix in suffixes]
        self.assertEqual(len(paths),5)
        for p in paths:
            d=json.loads(p.read_text(encoding='utf8'));raw=(p.parent/d['raw_output_file']).read_text(encoding='utf8')
            usage=[e['usage'] for line in raw.splitlines() if line.startswith('data: ') and line!='data: [DONE]' for e in [json.loads(line[6:])] if isinstance(e.get('usage'),dict) and e['usage'].get('completion_tokens',0)>0]
            self.assertEqual(len(usage),3,p.name)
            for measured,actual in zip(d['measurements'],usage):
                self.assertEqual(measured['prompt_tokens'],actual['prompt_tokens']);self.assertEqual(measured['completion_tokens'],actual['completion_tokens']);self.assertEqual(measured['cached_tokens'],actual['prompt_tokens_details']['cached_tokens'])
            self.assertNotIn('jazdz',raw.lower());self.assertNotIn('pjazdzyk',raw.lower())


class ProbeTests(unittest.TestCase):
    @staticmethod
    def sse(events):return io.BytesIO((''.join('data: '+json.dumps(e)+'\n\n' for e in events)+'data: [DONE]\n\n').encode())
    def test_grouped_sse_actual_tokens(self):
        events=[{'choices':[{'delta':{'content':'one two three'}}]},{'choices':[{'delta':{'content':' four five six'}}]},{'choices':[],'usage':{'completion_tokens':6,'prompt_tokens':120496,'prompt_tokens_details':{'cached_tokens':0}}}]
        opener=mock.Mock(return_value=self.sse(events));clock=mock.Mock(side_effect=[100.,123.,125.]);r,_,_=runner.stream_chat('http://unused/v1','alias','test',400,opener=opener,clock=clock);self.assertEqual(r['completion_tokens'],6);self.assertEqual(r['streamed_chunks'],2);self.assertEqual(r['decode_tps'],3);self.assertEqual(r['ttft_s'],23)
        payload=json.loads(opener.call_args.args[0].data);self.assertTrue(payload['stream_options']['include_usage']);self.assertNotIn('chat_template_kwargs',payload)
    def test_missing_usage_refuses(self):
        opener=mock.Mock(return_value=self.sse([{'choices':[{'delta':{'content':'a'}}]},{'choices':[{'delta':{'content':'b'}}]}]));clock=mock.Mock(side_effect=[0.,1.,2.]);self.assertRaisesRegex(RuntimeError,'Missing server-reported',runner.stream_chat,'http://unused/v1','m','p',400,opener=opener,clock=clock)
    def test_cache_hit_refuses(self):
        ev=[{'choices':[{'delta':{'content':'a'}}]},{'choices':[{'delta':{'content':'b'}}]},{'usage':{'completion_tokens':2,'prompt_tokens':10,'prompt_tokens_details':{'cached_tokens':3}}}];self.assertRaisesRegex(RuntimeError,'cache was reused',runner.stream_chat,'http://unused/v1','m','p',400,opener=mock.Mock(return_value=self.sse(ev)),clock=mock.Mock(side_effect=[0.,1.,2.]))
    def test_warmup_allows_single_event(self):
        r,_,_=runner.stream_chat('http://unused/v1','m','warm up',40,opener=mock.Mock(return_value=self.sse([{'choices':[{'delta':{'content':'ok'}}]}])),clock=mock.Mock(side_effect=[0.,1.]),measured=False);self.assertIsNone(r)
    def test_runner_requires_explicit_isolation_before_network(self):
        a=argparse.Namespace(metadata=str(ROOT/'benchmarks/inference-speed/metadata.example.json'),preset=PRESET,confirm_isolated=False)
        with mock.patch.object(runner,'stream_chat') as probe:
            self.assertRaisesRegex(ValueError,'confirm-isolated',runner.run,a);probe.assert_not_called()
    def test_full_runner_mocked_writes_flat_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'config').mkdir();shutil.copy(ROOT/'config/benchmark_types.json',r/'config/benchmark_types.json');p=r/'benchmarks/inference-speed/test-data';p.mkdir(parents=True);shutil.copy(runner.PRESETS/PRESET,p/PRESET)
            meta=r/'meta.json';meta.write_text((ROOT/'benchmarks/inference-speed/metadata.example.json').read_text(encoding='utf-8-sig'),encoding='utf8');log=r/'server.log';log.write_text('isolated server: cache disabled')
            a=argparse.Namespace(metadata=str(meta),preset=PRESET,confirm_isolated=True,server_log=str(log),url='http://unused/v1',model_id='alias',api_key_env=None)
            measurement=fixture()['measurements'][0]
            with mock.patch.object(runner,'ROOT',r),mock.patch.object(runner,'PRESETS',p),mock.patch.object(runner,'stream_chat',return_value=(measurement,['data: {}'],None)) as probe:
                d=runner.run(a);self.assertEqual(probe.call_count,4);out=r/'benchmarks/inference-speed'/d['model_family']/'results';self.assertTrue((out/(d['result_id']+'.json')).is_file());self.assertTrue((out/d['raw_output_file']).is_file());self.assertEqual(d['metrics']['token_generation_tps'],440);self.assertEqual(d['metrics']['peak_decode_tps'],440)


class BoardTests(unittest.TestCase):
    def test_compact_hardware_labels(self):
        h={'gpu':'NVIDIA GeForce RTX 5090 (32 GB)','vram_gb':32,'memory_kind':'dedicated'}
        self.assertEqual(board.compact_hardware(h),('RTX 5090','32GB ded.'))
        h.pop('memory_kind');self.assertEqual(board.compact_hardware(h),('RTX 5090','32GB (?)'))
        self.assertEqual(board.compact_hardware({'gpu':'GB10','ram_gb':128,'memory_kind':'unified'}),('GB10','128GB unif.'))
        self.assertEqual(board.compact_hardware({'gpu':'NVIDIA GB10 (128 GB unified memory)','vram_gb':128}),('GB10','128GB unif.'))
        self.assertEqual(board.compact_hardware({'gpu':'GB10'}),('GB10','(?)'))
        self.assertEqual(board.compact_hardware({'gpu':'RTX 5090','vram_gb':64,'memory_kind':'dedicated','gpu_count':2}),('2x RTX 5090','64GB ded.'))
        self.assertEqual(board.compact_hardware({'ram_gb':64,'memory_kind':'cpu'}),('CPU only','64GB RAM'))
    def test_model_first_peak_from_saved_evidence_and_result_links(self):
        self.assertEqual(board.STACK_HEADERS[:6],['Model','Prefill est. t/s','Decode t/s','Peak decode t/s','GPU','Memory'])
        known={'be1db8','abc042','8cfe2a','b370db','a284a2','9a2888','eca743'}
        rows=[]
        for path,d in board.collect_results(str(ROOT)):
            if d['result_id'].rsplit('-',1)[-1] in known:
                rows.append({'id':d['result_id'],'data':d,'_dir':path})
        values,_=board.stack_rows(rows,CFG)
        self.assertEqual(len(values),7)
        self.assertEqual([(v[2],v[3]) for v,_ in values], [('477.18','493.47'),('442.16','459.8'),('425.169','432.282'),('376.427','392.645'),('271.18','271.929'),('135.3','136.9'),('101.4','102.4')])
        for _,path in values:self.assertTrue((ROOT/path).is_file(),path)
        a=fixture();a['protocol_version']='1.1'
        self.assertEqual(board.peak_decode_cell({'data':a}),'')
    def test_one_table_legacy_v11_and_v10_included_unranked_and_sort(self):
        a=fixture();b=copy.deepcopy(a);b['protocol_version']='1.1';b['metrics']['token_generation_tps']=101.4;b['tool']['name']='llama-server';b['settings'].pop('engine');b['settings']['mtp_enabled']=False;c=copy.deepcopy(b);c['protocol_version']='1.0';c['metrics']['token_generation_tps']=999
        entries=[{'id':str(i),'data':d,'_model':d['model_family']} for i,d in enumerate((b,c,a))];lines,warnings=board.render_type('inference-speed',entries,CFG);text='\n'.join(lines);self.assertEqual(text.count('<table>'),1);self.assertIn('101.4',text);self.assertNotIn('>999<',text);self.assertIn('Legacy: 999 chunks/s.',text);self.assertIn('>no-data<',text);self.assertLess(text.index('>430<'),text.index('>101.4<'));self.assertIn('llama.cpp',text);self.assertFalse(warnings)
    def test_html_has_same_live_rows_and_filters(self):
        cfg=board.load_config(str(ROOT));html=board.render_html(cfg,str(ROOT));md=board.render(cfg,str(ROOT))[0];self.assertEqual(html.count('<tbody>'),1);self.assertEqual(md.count('<table>'),1)
        for label in ('GPU driver','Workload','Engine','Speculation','Thinking'):self.assertIn(label,html)
        self.assertIn('data-filter=',html)
        self.assertEqual(html.count('<tbody><tr>') ,1)
        self.assertEqual(html.count('<tr>')-1,md.count('<tr>')-1)
    def test_legacy_gb10_rows_preserve_metadata_without_false_token_rates(self):
        entries=[{'id':d['result_id'],'data':d,'_dir':path} for path,d in board.collect_results(str(ROOT)) if d['result_id'].rsplit('-',1)[-1] in ('e15f92','b7a371')]
        rows,historical=board.stack_rows(entries,CFG)
        self.assertEqual(historical,2)
        self.assertEqual(len(rows),2)
        cells=[dict(zip(board.STACK_HEADERS,values)) for values,_ in rows]
        for cell in cells:
            self.assertEqual(cell['GPU'],'GB10')
            self.assertEqual(cell['Memory'],'128GB unif.')
            for name in ('Prefill est. t/s','Decode t/s','Peak decode t/s','Input tokens','Output tokens','GPU driver'):
                self.assertEqual(cell[name],'no-data')
        sglang=next(cell for cell in cells if cell['Engine']=='SGLang')
        self.assertEqual(sglang['Speculation'],'DFLASH')
        self.assertIn('7.9 chunks/s',sglang['Comment'])
        self.assertIn('Warm-cache TTFT',sglang['Comment'])
    def test_generated_output_deterministic(self):
        cfg=board.load_config(str(ROOT));self.assertEqual(board.render_html(cfg,str(ROOT)),board.render_html(cfg,str(ROOT)));self.assertEqual(board.render(cfg,str(ROOT))[0],board.render(cfg,str(ROOT))[0])

if __name__=='__main__':unittest.main()

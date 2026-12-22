"""Offline regression tests for the engine-neutral protocol. No live API or GPU use."""
import argparse
import copy
import io
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest import mock
import subprocess
import sys
import zipfile
import hashlib

import generate_leaderboard as board
import run_benchmark as runner
import speed_protocol as protocol
import validate_results as validator
import setup as installer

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
        with tempfile.TemporaryDirectory() as tmp:
            metadata=Path(tmp)/'meta.json'
            d=json.loads((ROOT/'benchmarks/inference-speed/metadata.example.json').read_text(encoding='utf-8-sig'));d['contributor']='Tester';metadata.write_text(json.dumps(d),encoding='utf8')
            a=argparse.Namespace(metadata=str(metadata),preset=PRESET,confirm_isolated=False)
            with mock.patch.object(runner,'stream_chat') as probe:
                self.assertRaisesRegex(ValueError,'confirm-isolated',runner.run,a);probe.assert_not_called()
    def test_check_only_does_not_contact_server_or_write_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);meta=p/'metadata.json';log=p/'config.txt'
            d=json.loads((ROOT/'benchmarks/inference-speed/metadata.example.json').read_text(encoding='utf-8-sig'))
            d['contributor']='Tester';meta.write_text(json.dumps(d),encoding='utf8');log.write_text('Isolated instance; cache disabled',encoding='utf8')
            a=argparse.Namespace(metadata=str(meta),preset=PRESET,confirm_isolated=False,check_only=True,server_log=str(log),url='http://unused/v1',model_id='alias',api_key_env=None)
            with mock.patch.object(runner,'stream_chat') as probe, mock.patch.object(runner.Path,'mkdir') as mkdir:
                self.assertIsNone(runner.run(a));probe.assert_not_called();mkdir.assert_not_called()
            d['contributor']='your-github-name';meta.write_text(json.dumps(d),encoding='utf8')
            with mock.patch.object(runner,'stream_chat') as probe:
                self.assertRaisesRegex(ValueError,'example contributor',runner.run,a);probe.assert_not_called()
    def test_archived_probes_require_explicit_legacy_opt_in(self):
        for model in ('qwen3.8-27b','qwen4-35b-a3b'):
            out=subprocess.run([sys.executable,str(ROOT/'benchmarks/inference-speed'/model/'probe.py'),'--preset',PRESET],capture_output=True,text=True,timeout=15)
            self.assertNotEqual(out.returncode,0);self.assertIn('Archived probe',out.stderr)
    def test_full_runner_mocked_writes_flat_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'config').mkdir();shutil.copy(ROOT/'config/benchmark_types.json',r/'config/benchmark_types.json');p=r/'benchmarks/inference-speed/test-data';p.mkdir(parents=True);shutil.copy(runner.PRESETS/PRESET,p/PRESET)
            meta=r/'meta.json';meta.write_text((ROOT/'benchmarks/inference-speed/metadata.example.json').read_text(encoding='utf-8-sig').replace('your-github-name','Tester'),encoding='utf8');log=r/'server.log';log.write_text('isolated server: cache disabled')
            a=argparse.Namespace(metadata=str(meta),preset=PRESET,confirm_isolated=True,server_log=str(log),url='http://unused/v1',model_id='alias',api_key_env=None)
            measurement=fixture()['measurements'][0]
            with mock.patch.object(runner,'ROOT',r),mock.patch.object(runner,'PRESETS',p),mock.patch.object(runner,'stream_chat',return_value=(measurement,['data: {}'],None)) as probe:
                d=runner.run(a);self.assertEqual(probe.call_count,4);out=r/'benchmarks/inference-speed'/d['model_family']/'results';self.assertTrue((out/(d['result_id']+'.json')).is_file());self.assertTrue((out/d['raw_output_file']).is_file());self.assertEqual(d['metrics']['token_generation_tps'],440);self.assertEqual(d['metrics']['peak_decode_tps'],440)


class BoardTests(unittest.TestCase):
    def test_speed_columns_have_at_most_two_decimals(self):
        self.assertEqual(board.speed_cell(24217.111),'24217.11')
        self.assertEqual(board.speed_cell(425.169),'425.17')
        self.assertEqual(board.speed_cell(440),'440')
        self.assertEqual(board.speed_cell(None),'')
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
        self.assertEqual([(v[2],v[3]) for v,_ in values], [('477.18','493.47'),('442.16','459.8'),('425.17','432.28'),('376.43','392.65'),('271.18','271.93'),('135.3','136.9'),('101.4','102.4')])
        for _,path in values:self.assertTrue((ROOT/path).is_file(),path)
        a=fixture();a['protocol_version']='1.1'
        self.assertEqual(board.peak_decode_cell({'data':a}),'')
    def test_one_table_legacy_v11_included_v10_archived_and_sort(self):
        a=fixture();b=copy.deepcopy(a);b['protocol_version']='1.1';b['metrics']['token_generation_tps']=101.4;b['tool']['name']='llama-server';b['settings'].pop('engine');b['settings']['mtp_enabled']=False;c=copy.deepcopy(b);c['protocol_version']='1.0';c['metrics']['token_generation_tps']=999
        entries=[{'id':str(i),'data':d,'_model':d['model_family']} for i,d in enumerate((b,c,a))];lines,warnings=board.render_type('inference-speed',entries,CFG);text='\n'.join(lines);self.assertEqual(text.count('<table>'),1);self.assertIn('101.4',text);self.assertNotIn('>999<',text);self.assertNotIn('999 chunks/s',text);self.assertIn('>no-data<',text);self.assertLess(text.index('>430<'),text.index('>101.4<'));self.assertIn('llama.cpp',text);self.assertFalse(warnings)
    def test_orders_by_model_then_decode_then_gpu(self):
        entries = []
        for model, rate, gpu in [
            ('model-b', 900, 'RTX 5090'),
            ('model-a', 400, 'RTX 5080'),
            ('model-a', None, 'RTX 4060'),
            ('model-a', 400, 'NVIDIA GeForce RTX 5070'),
            ('model-a', 500, 'RTX 5090'),
        ]:
            data = fixture()
            data['model_family'] = model
            data['metrics']['token_generation_tps'] = rate
            data['hardware']['gpu'] = gpu
            entries.append({'id': str(len(entries)), 'data': data})
        rows, _ = board.stack_rows(entries, CFG)
        self.assertEqual([(row[0], row[2], row[4]) for row, _ in rows], [
            ('model-a', '500', 'RTX 5090'),
            ('model-a', '400', 'RTX 5070'),
            ('model-a', '400', 'RTX 5080'),
            ('model-a', 'no-data', 'RTX 4060'),
            ('model-b', '900', 'RTX 5090'),
        ])
    def test_html_has_same_live_rows_and_filters(self):
        cfg = board.load_config(str(ROOT))
        html = board.render_html(cfg, str(ROOT))
        md = board.render(cfg, str(ROOT))[0]
        self.assertEqual(md.count('<table>'), 1)
        for label in ('GPU driver', 'Workload', 'Engine', 'Speculation', 'Thinking'):
            self.assertIn(label, html)
        self.assertIn('data-filter=', html)
        groups = re.findall(r'<tbody aria-label="([^"]+)">(.*?)</tbody>', html, re.DOTALL)
        self.assertGreater(len(groups), 1)
        labels = [label for label, _ in groups]
        self.assertEqual(labels, sorted(set(labels)))
        self.assertEqual(labels, re.findall(r'<tbody aria-label="([^"]+)">', md))
        for label, group in groups:
            self.assertIn(f'<th scope="rowgroup" colspan="{len(board.STACK_HEADERS)}">{label}</th>', group)
            self.assertEqual(set(re.findall(r'<tr>\s*<td>([^<]+)</td>', group)), {label})
        self.assertEqual(html.count('<tr>'), md.count('<tr>'))
    def test_legacy_gb10_archived_without_false_token_rates(self):
        entries=[{'id':d['result_id'],'data':d,'_dir':path} for path,d in board.collect_results(str(ROOT)) if d['result_id'].rsplit('-',1)[-1] in ('e15f92','b7a371')]
        rows,historical=board.stack_rows(entries,CFG)
        self.assertEqual(historical,2)
        self.assertEqual(rows,[])
        for entry in entries:self.assertTrue((ROOT/board.result_rel_path(entry)).is_file())
    def test_generated_output_deterministic(self):
        cfg=board.load_config(str(ROOT));self.assertEqual(board.render_html(cfg,str(ROOT)),board.render_html(cfg,str(ROOT)));self.assertEqual(board.render(cfg,str(ROOT))[0],board.render(cfg,str(ROOT))[0])


class SetupTests(unittest.TestCase):
    @staticmethod
    def releases():
        return [
            {'tag_name':'b13043','assets':[{'name':n} for n in [
                'llama-b13043-bin-win-cuda-13.5-x64.zip',
                'cudart-llama-b13043-bin-win-cuda-12.4-x64.zip',
                'llama-b13043-bin-ubuntu-cuda-13.5-arm64.tar.gz',
                'cudart-llama-b13043-bin-ubuntu-cuda-13.5-arm64.tar.gz',
                'llama-b13043-bin-ubuntu-arm64.tar.gz',
                'llama-b13043-bin-ubuntu-vulkan-arm64.tar.gz',
                'llama-b13043-bin-macos-arm64.tar.gz'
            ]]},
            {'tag_name':'b13042','assets':[{'name':n} for n in [
                'llama-b13042-bin-win-cuda-12.4-x64.zip',
                'cudart-llama-bin-win-cuda-12.4-x64.zip',
                'llama-b13042-bin-win-cpu-x64.zip',
                'llama-b13042-bin-win-vulkan-x64.zip'
            ]]}
        ]
    def test_backend_and_architecture_never_silently_substituted(self):
        releases=self.releases()
        assets,tag,_=installer.pick_assets(releases,'cuda',max_cuda=(13,5),system='Windows',machine='AMD64')
        self.assertEqual(tag,'b13042');self.assertEqual(len(assets),2);self.assertTrue(all('12.4' in a['name'] for a in assets))
        assets,tag,_=installer.pick_assets(releases,'cuda',max_cuda=(13,5),system='Linux',machine='aarch64')
        self.assertEqual(tag,'b13043');self.assertTrue(all('cuda-13.5-arm64' in a['name'] for a in assets))
        self.assertIsNone(installer.pick_assets(releases,'cuda',max_cuda=(12,8),system='Linux',machine='aarch64')[0])
        self.assertIn('vulkan-arm64',installer.pick_assets(releases,'vulkan',system='Linux',machine='aarch64')[0][0]['name'])
        self.assertIn('macos-arm64',installer.pick_assets(releases,'metal',system='Darwin',machine='arm64')[0][0]['name'])
        self.assertIsNone(installer.pick_assets(releases,'cuda',system='Linux',machine='riscv64')[0])
    def test_default_setup_and_install_plan_do_not_download(self):
        with mock.patch.object(installer,'http_get_json') as fetch, mock.patch.object(installer,'download_with_progress') as download, mock.patch.object(installer,'driver_cuda_version') as detect:
            self.assertEqual(installer.main([]),0)
            fetch.assert_not_called();download.assert_not_called();detect.assert_not_called()
        with mock.patch.object(installer,'http_get_json',return_value=self.releases()), mock.patch.object(installer.platform,'system',return_value='Linux'), mock.patch.object(installer.platform,'machine',return_value='aarch64'), mock.patch.object(installer,'download_with_progress') as download, mock.patch.object(installer.tempfile,'mkdtemp') as mkdir:
            self.assertTrue(installer.install_llama_cpp(False,'vulkan',plan=True));download.assert_not_called();mkdir.assert_not_called()
    def test_installer_verifies_and_isolates_release_without_starting_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);tools=root/'tools';tools.mkdir();dest=tools/'llama.cpp'
            archive=io.BytesIO()
            with zipfile.ZipFile(archive,'w') as zf:
                zf.writestr('llama-server.exe','offline test fixture, not executable')
            data=archive.getvalue()
            asset={'name':'llama-b1-bin-win-vulkan-x64.zip','size':len(data),'digest':'sha256:'+hashlib.sha256(data).hexdigest(),'browser_download_url':'https://unused.invalid/archive.zip'}
            releases=[{'tag_name':'b1','assets':[asset]}]
            def mock_download(_url,path):Path(path).write_bytes(data)
            with mock.patch.object(installer,'TOOLS_DIR',str(tools)), mock.patch.object(installer,'LLAMA_DIR',str(dest)), mock.patch.object(installer,'SERVER_BIN','llama-server.exe'), mock.patch.object(installer,'http_get_json',return_value=releases), mock.patch.object(installer.platform,'system',return_value='Windows'), mock.patch.object(installer.platform,'machine',return_value='AMD64'), mock.patch.object(installer,'download_with_progress',side_effect=mock_download) as download, mock.patch.object(installer.subprocess,'run') as process:
                self.assertTrue(installer.install_llama_cpp(False,'vulkan'))
                first=list(dest.glob('*/llama-server.exe'));self.assertEqual(len(first),1)
                self.assertTrue(installer.install_llama_cpp(False,'vulkan'));self.assertEqual(download.call_count,1)
                self.assertTrue(installer.install_llama_cpp(True,'vulkan'));self.assertEqual(len(list(dest.glob('*/llama-server.exe'))),2)
                self.assertEqual(first[0].read_text(),'offline test fixture, not executable')
                process.assert_not_called()
            bad=root/'bad.zip';bad.write_bytes(data)
            self.assertRaisesRegex(RuntimeError,'SHA-256',installer.verify_archive,str(bad),dict(asset,digest='sha256:'+'0'*64))

if __name__=='__main__':unittest.main()

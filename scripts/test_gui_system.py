"""Exercise real NiceGUI server-side handlers, optionally with physical UART."""
import argparse, asyncio, json, time, traceback, zipfile, io, html
from pathlib import Path
from datetime import datetime, timezone
import httpx
from nicegui import ui, core
from nicegui.testing.general import prepare_simulation
from nicegui.testing.user import User
from nicegui.elements.upload_files import SmallFileUpload

async def main(args):
    from bearing import web_monitor as w, performance as p
    from bearing.model_io import read_model, reference_prediction
    from bearing.build_feature_table import load_labels, BEARING_CODE
    from unittest.mock import patch
    out=Path(args.output); out.mkdir(parents=True,exist_ok=False)
    results=[]; evidence=[]; downloads=[]
    async def case(name, fn):
        t=time.monotonic()
        try: await fn(); state='PASS'; detail=''
        except Exception as e: state='FAIL'; detail=traceback.format_exc()
        results.append(dict(test=name,status=state,detail=detail,seconds=time.monotonic()-t)); print(state,name,detail,flush=True)
    def skip(name,why): results.append(dict(test=name,status='SKIP',detail=why)); print('SKIP',name,why,flush=True)
    def require(ok,msg):
        if not ok: raise AssertionError(msg)
    prepare_simulation()
    try:
      async with core.app.router.lifespan_context(core.app):
       async with httpx.AsyncClient(transport=httpx.ASGITransport(core.app),base_url='http://test') as h:
        u=User(h); c=await u.open('/'); s=p.SESSIONS[next(iter(p.SESSIONS))]
        def element(cls,pred): return next(e for e in c.elements.values() if isinstance(e,cls) and pred(e))
        source=element(ui.select,lambda e:e.value=='Virtual'); engine=element(ui.select,lambda e:e.value=='Python only'); condition=element(ui.select,lambda e:e.value=='healthy')
        model_upload=element(ui.upload,lambda e:'model JSON' in e._props.get('label','')); mat_upload=element(ui.upload,lambda e:'MAT recording' in e._props.get('label',''))
        def rows(): return [r for exp in s['experiments'].values() for r in exp['rows']]
        async def wait(pred,description,timeout=30):
            until=time.monotonic()+timeout
            while not pred():
                if time.monotonic()>until: raise TimeoutError(description)
                await asyncio.sleep(.1)
        def label(text): return any(getattr(e,'text','')==text for e in c.elements.values())
        async def click(name): u.find(name).click(); await asyncio.sleep(.15)
        async def upload(el,path,mime):
            with c: await el.handle_uploads([SmallFileUpload(path.name,mime,path.read_bytes())])
            await wait(lambda:label('Loaded '+path.name),'upload '+str(path))
        async def infer(model,mode):
            n=len(rows()); await click('Step'); await wait(lambda:len(rows())>n,'new inference'); r=rows()[-1]; m=r['metadata']; evidence.append(r)
            require(m['mode']==mode and m['model_hash']==p.digest(model),'wrong source/model')
            q,ref,cls=reference_prediction(m['features'],model)
            require(list(map(int,q))==m['int8_inputs'] and list(ref)==r['reference'] and cls==r['reference_class'],'reference mismatch')
            if args.hardware: require(r['fpga']==r['reference'] and r['match'] is True and r['cycles']>0 and m['model_acknowledged'] and m['firmware']=='0x00140001','hardware parity/ack failed')
            else: require(r['fpga'] is None,'unexpected hardware result')
            return r
        async def connect():
            await click('Discover ports'); element(ui.input,lambda e:e._props.get('label')=='Serial port').set_value(args.port); await click('Connect FPGA'); await wait(lambda:label('Firmware verified'),'firmware verification'); engine.set_value('Python + FPGA')
        if args.hardware:
            await case('Connect physical FPGA',connect)
            require(results[-1]['status']=='PASS','Cannot continue without verified hardware')
        else: skip('Connect physical FPGA','Python-only mode')
        async def load(path):
            await upload(model_upload,path,'application/json'); model=read_model(path)
            if args.hardware:
                await click('Program model'); await wait(lambda:label('Model load acknowledged'),'model acknowledgement')
            return model
        models=[w.MODEL]+[Path(f'docs/evidence/fbcm4_historical/fbcm4_{n}/bearing_model.json') for n in (8,16,24)]+[w.MODEL]
        for i,path in enumerate(models):
            async def manual():
                source.set_value('Manual'); model=await load(path)
                controls=[e for e in c.elements.values() if isinstance(e,ui.number) and getattr(e,'format',None)=='%.9g']
                require(len(controls)==model['input_size'],'manual control count')
                for factor in (0,.25,.6,-.25):
                    for j,e in enumerate(controls): e.set_value(float(factor if j==0 else 0))
                    await infer(model,'Manual')
            await case(f'Model {i+1}: {path.parent.name}',manual)
        model=read_model(w.MODEL)
        for fault in w.CONDITIONS:
            async def virtual():
                source.set_value('Virtual'); condition.set_value(fault)
                element(ui.number,lambda e:e._props.get('label')=='Severity').set_value(0 if fault=='healthy' else .6)
                r=await infer(model,'Virtual'); require(r['metadata']['virtual']['condition']==fault,'wrong virtual condition')
            await case('Virtual '+fault,virtual)
        labels=load_labels(Path('bearing/paderborn_labels_official.csv'))
        paths={}
        for root in args.data_root:
            for path in sorted(Path(root).rglob('*.mat')):
                match=BEARING_CODE.search(path.stem)
                if match and labels.get(match.group(1).upper()) in (0,1): paths.setdefault(labels[match.group(1).upper()],path)
        for cls,explicit in [(0,args.healthy_mat),(1,args.damaged_mat)]:
            path=Path(explicit) if explicit else paths.get(cls)
            if not path:
                if args.require_recordings:
                    results.append(dict(test='Recorded class '+str(cls),status='FAIL',detail='Required local MAT file missing')); print('FAIL Recorded class',cls,flush=True)
                else: skip('Recorded class '+str(cls),'No local MAT file supplied')
                continue
            async def recorded():
                await upload(mat_upload,path,'application/octet-stream'); r=await infer(model,'Recorded'); require(r['metadata']['recording']['ground_truth']==cls,'wrong recording label'); require(r['metadata']['recording']['source_file']==path.name,'wrong recording'); await infer(model,'Recorded')
            await case('Recorded class '+str(cls),recorded)
        async def controls():
            source.set_value('Manual'); await click('Reset'); n=len(rows()); await click('Run'); await wait(lambda:len(rows())>=n+2,'RUN two windows'); await click('Pause'); await asyncio.sleep(1); n=len(rows()); await asyncio.sleep(1); require(len(rows())==n,'PAUSE did not stop'); await infer(model,'Manual'); await click('Reset'); require(s['active'] is None and len(rows())==n+1,'RESET archive isolation')
        await case('Run pause step reset',controls)
        async def export():
            await infer(model,'Manual')
            with patch.object(ui,'download',side_effect=lambda data,name:downloads.append((data,name))): await click('Export results')
            require(bool(downloads),'no export'); data,name=downloads[-1]; require(zipfile.ZipFile(io.BytesIO(data)).testzip() is None,'invalid ZIP'); (out/name).write_bytes(data)
        await case('GUI export ZIP',export)
        async def dashboard():
            await click('Practical experiments'); require(all(w.experiments_guide.content(i) for i in range(6)),'missing guide')
            v=User(h); pc=await v.open('/performance/'+next(iter(p.SESSIONS))); await asyncio.sleep(.7)
            sel=next(e for e in pc.elements.values() if isinstance(e,ui.select) and e.value=='Live'); sel.set_value(next(iter(s['experiments']))); await asyncio.sleep(.7)
            for name in ['SIM / IMP verification','Diagnostic performance','Latency & throughput','Quantisation analysis','FPGA implementation','Batch experiments','Engineering report','Metric reference guide']: v.find(name).click(); await asyncio.sleep(.1)
        await case('Guide and performance navigation',dashboard)
        evidence=rows()
        if args.hardware:
            require(all(r.get('match') is True and r.get('fpga')==r.get('reference') and r.get('cycles',0)>0 for r in evidence),'At least one continuous or stepped hardware inference failed parity')
    except Exception: results.append(dict(test='Suite infrastructure',status='FAIL',detail=traceback.format_exc()))
    summary=dict(mode='physical UART' if args.hardware else 'Python only',tests=results,counts={k:sum(r['status']==k for r in results) for k in ('PASS','FAIL','SKIP')},inferences=len(evidence))
    (out/'summary.json').write_text(json.dumps(summary,indent=2)); (out/'inferences.json').write_text(json.dumps(evidence,indent=2,default=str))
    (out/'system_validation.html').write_text('<!doctype html><meta charset=utf-8><title>System validation</title><h1>FBCM system validation</h1><p>'+html.escape(summary['mode'])+' · '+html.escape(str(summary['counts']))+'</p><table border=1 cellpadding=8><tr><th>Test</th><th>Status</th><th>Details</th></tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(r.get(k,'')))+'</td>' for k in ('test','status','detail'))+'</tr>' for r in results)+'</table>',encoding='utf-8')
    print(json.dumps(summary['counts']),out,flush=True)
    return int(bool(summary['counts']['FAIL'] or (args.require_recordings and summary['counts']['SKIP']>int(not args.hardware))))

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--hardware',action='store_true'); ap.add_argument('--port'); ap.add_argument('--data-root',action='append',default=[]); ap.add_argument('--healthy-mat'); ap.add_argument('--damaged-mat'); ap.add_argument('--require-recordings',action='store_true'); ap.add_argument('--output',default='engineering_reports/system_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')); args=ap.parse_args()
    if args.hardware and not args.port: ap.error('--hardware requires --port')
    raise SystemExit(asyncio.run(main(args)))

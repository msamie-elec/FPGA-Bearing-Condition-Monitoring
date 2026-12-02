import asyncio,httpx
from pathlib import Path
from nicegui import ui,core
from nicegui.testing.general import prepare_simulation
from nicegui.testing.user import User
from nicegui.elements.upload_files import SmallFileUpload
async def main():
 from bearing import web_monitor as w,performance as p
 prepare_simulation()
 async with core.app.router.lifespan_context(core.app):
  async with httpx.AsyncClient(transport=httpx.ASGITransport(core.app),base_url='http://test') as h:
   u=User(h); c=await u.open('/'); print('PASS workspace',flush=True)
   source=next(e for e in c.elements.values() if isinstance(e,ui.select) and e.value=='Virtual'); source.set_value('Manual')
   upload=next(e for e in c.elements.values() if isinstance(e,ui.upload) and 'model JSON' in e._props.get('label',''))
   token=next(iter(p.SESSIONS)); s=p.SESSIONS[token]
   models=[(w.MODEL,[8,4,2],[0,1])]+[(Path(f'docs/evidence/fbcm4_historical/fbcm4_{n}/bearing_model.json'),d,r) for n,d,r in [(8,[8,8,2],[0,-7]),(16,[16,8,2],[0,-35]),(24,[24,16,8,2],[0,-5])]]+[(w.MODEL,[8,4,2],[0,1])]
   for path,d,r in models:
    with c: await upload.handle_uploads([SmallFileUpload(path.name,'application/json',path.read_bytes())])
    await asyncio.sleep(.5)
    u.find('Step').click(); await asyncio.sleep(.5)
    row=s['experiments'][s['active']]['rows'][-1]; assert row['metadata']['topology']==d,(d,row); assert row['reference']==r,(d,row['reference']); assert row['fpga'] is None
    print('PASS model upload and inference',d,r,flush=True)
   assert len(s['experiments'])==5
   u.find('Reset').click(); await asyncio.sleep(.1); assert s['active'] is None; print('PASS reset preserves archived experiments',flush=True)
   u.find('Practical experiments').click(); await asyncio.sleep(.1); print('PASS practical navigation',flush=True)
   for i in range(6): assert w.experiments_guide.content(i); print('PASS guide content',i+1,flush=True)
   v=User(h); pc=await v.open('/performance/'+token); await asyncio.sleep(.7)
   selection=next(e for e in pc.elements.values() if isinstance(e,ui.select) and e.value=='Live'); selection.set_value('EXP-005'); await asyncio.sleep(.7)
   assert any(getattr(e,'text','')=='Experimental — not accepted' for e in pc.elements.values()); print('PASS performance metadata and archived selection',flush=True)
   for name in ['SIM / IMP verification','Diagnostic performance','Latency & throughput','Quantisation analysis','FPGA implementation','Batch experiments','Engineering report','Metric reference guide']:
    v.find(name).click(); await asyncio.sleep(.05); print('PASS dashboard navigation',name,flush=True)
asyncio.run(main())

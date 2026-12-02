"""FBCM_35: local single-workspace NiceGUI candidate."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import numpy as np
from nicegui import ui, app, run
from .analysis import analyze_simulation
from .simulator import BearingConfig, CONDITIONS
from .advanced_features import NAMES, extract
from .model_io import read_model, reference_prediction
from .nn_inspector import trace
from .measured import read_recording, replay_window
from .axi_application import program, compare
from host.bearing_axi_serial import BearingAxiBoard, verify_firmware
from .plot_export import export_plots
ROOT=Path(__file__).resolve().parent
MODEL=ROOT.parent/'build/bearing/topology_search/bearing_model.json'
app.add_static_files('/assets',str(ROOT/'qt_assets'))
CSS='''<style>body{background:#edf3f8;color:#17354d;font-family:Segoe UI,Arial,sans-serif}.nicegui-content{padding:0;gap:0}.mast{background:#153249;color:white;padding:10px 18px}.mast a{color:#c5e4ff}.workspace{display:grid;grid-template-columns:235px minmax(0,1fr) 245px;gap:10px;width:100%;align-items:start}.panel{background:white;border:1px solid #cbd9e7;border-radius:9px;padding:12px;min-width:0;gap:8px}.heading{font-size:17px;font-weight:700}.q-tab{min-height:40px}.q-field--dense .q-field__control{min-height:36px}.q-tab-panel{padding:10px}.q-btn{font-size:12px}.q-table td{font-variant-numeric:tabular-nums}@media(max-width:1000px){.workspace{grid-template-columns:200px minmax(0,1fr)}.hardware{grid-column:1/-1}}@media(max-width:650px){.workspace{grid-template-columns:1fr}}</style>'''
PAGES=['Main workspace','Project overview','Data & modelling','FPGA & IP','Practical experiments']
@ui.page('/')
def page():
    ui.add_head_html(CSS)
    model=read_model(MODEL); board=None; firmware=None; loaded=False; last_ok=0; busy=False; playing=False; record=None; analysis=None; pairs=[]; values=[]; manual=[]; last=None; context={}; started=time.monotonic()
    with ui.row().classes('mast w-full items-center justify-between'):
        with ui.column().classes('gap-0'):
            ui.label('FPGA NEURAL ACCELERATOR').classes('text-xl font-bold')
            ui.label('Bearing condition monitoring · FBCM_35').classes('text-sm')
        ui.link('Reusable neural IP ↗','https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator',new_tab=True)
    with ui.tabs().classes('w-full bg-white') as tabs:
        pages=[ui.tab(n) for n in PAGES]
    with ui.tab_panels(tabs,value=pages[0]).classes('w-full bg-transparent'):
        with ui.tab_panel(pages[0]):
            with ui.element('div').classes('workspace'):
                with ui.column().classes('panel'):
                    ui.label('01 · Input source').classes('heading')
                    source=ui.select(['Virtual','Recorded','Manual'],value='Virtual').props('dense outlined').classes('w-full')
                    with ui.column().classes('w-full gap-1') as virtual:
                        ui.image('/assets/experiment_rig.svg').props('fit=contain').style('height:85px')
                        condition=ui.select(list(CONDITIONS),value='healthy',label='Condition').props('dense outlined').classes('w-full')
                        params={}
                        for key,label,val,lo,hi,inc in [('rpm','RPM',1500,300,3600,50),('load','Load',1,.1,2,.1),('severity','Severity',0,0,1,.05),('noise','Noise',.05,0,1,.05)]:
                            n=ui.number(label,value=val,min=lo,max=hi,step=inc).props('dense outlined').classes('w-full'); params[key]=n
                            slider=ui.slider(min=lo,max=hi,step=inc,value=val).classes('w-full'); slider.bind_value(n)
                    with ui.column().classes('w-full gap-1') as recorded:
                        ui.upload(label='Open MAT recording',auto_upload=True,on_upload=lambda e:upload(e,False)).props('accept=.mat').classes('w-full')
                        record_info=ui.label('No recording loaded').classes('text-xs break-all')
                        offset=ui.number('Next window start sample',value=0,min=0,step=8192).props('dense outlined').classes('w-full')
                    ui.label('Manual inputs are edited in Features.').classes('text-xs').bind_visibility_from(source,'value',lambda v:v=='Manual')
                    ui.link('Official dataset','https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter',new_tab=True)
                with ui.column().classes('panel'):
                    ui.label('02 · Neural accelerator').classes('heading')
                    with ui.tabs().classes('w-full') as inner:
                        nt=ui.tab('Neural network'); st=ui.tab('Signals / FFT'); ft=ui.tab('Features')
                    with ui.tab_panels(inner,value=nt).classes('w-full'):
                        with ui.tab_panel(nt):
                            network=ui.element('div').classes('w-full'); topology=ui.label(''); detail=ui.label('Host arithmetic inspector').classes('text-sm')
                            with ui.row().classes('w-full items-center'):
                                layer=ui.number('Layer (1-based)',value=1,min=1,step=1).props('dense').classes('w-28'); neuron=ui.number('Neuron',value=0,min=0,step=1).props('dense').classes('w-24'); inp=ui.number('Input',value=0,min=0,step=1).props('dense').classes('w-24'); ui.button('Inspect',on_click=lambda:inspect())
                            history=ui.echart({'animation':False,'legend':{'data':['SIM healthy','SIM damaged','IMP healthy','IMP damaged']},'tooltip':{'trigger':'axis'},'xAxis':{'type':'category'},'yAxis':{'type':'value','name':'Score'},'series':[{'name':n,'type':'line','showSymbol':False,'data':[],'lineStyle':{'type':'dashed' if i>=2 else 'solid'},'color':['#2869a8','#19856b','#cc802b','#a34d85'][i]} for i,n in enumerate(['SIM healthy','SIM damaged','IMP healthy','IMP damaged'])]}).classes('w-full h-48')
                        with ui.tab_panel(st):
                            charts=[]
                            for name,xname in [('Vibration','Time (s)'),('Motor current','Time (s)'),('Vibration FFT','Hz'),('Current FFT','Hz')]:
                                charts.append(ui.echart({'animation':False,'title':{'text':name,'textStyle':{'fontSize':13}},'grid':{'top':30,'bottom':35,'left':65,'right':20},'xAxis':{'type':'value','name':xname,'nameLocation':'middle','nameGap':22},'yAxis':{'type':'value'},'series':[{'type':'line','showSymbol':False,'data':[]}]}).classes('w-full h-40'))
                        with ui.tab_panel(ft):
                            feature_box=ui.column().classes('w-full gap-1')
                with ui.column().classes('panel hardware'):
                    ui.label('03 · FPGA setup').classes('heading'); ui.image('/assets/board.svg').props('fit=contain').style('height:90px')
                    fw=ui.label('Firmware: not connected'); ack=ui.label('Model: not programmed'); uart=ui.label('UART: inactive'); port=ui.input('Serial port',value='COM4').props('dense outlined').classes('w-full')
                    ui.button('Connect FPGA',on_click=lambda:connect()).classes('w-full'); ui.upload(label='Load model JSON',auto_upload=True,on_upload=lambda e:upload(e,True)).props('accept=.json').classes('w-full'); ui.button('Program model',on_click=lambda:program_model()).classes('w-full')
                    ui.separator(); ui.label('04 · Execution').classes('heading'); engine=ui.select(['Python only','Python + FPGA'],value='Python only').props('dense outlined').classes('w-full')
                    ui.button('Run',on_click=lambda:start()).classes('w-full');
                    with ui.row().classes('gap-1'):
                        ui.button('Pause',on_click=lambda:pause());ui.button('Step',on_click=lambda:step());ui.button('Reset',on_click=lambda:reset())
                    sim=ui.label('SIM —').style('color:#2869a8'); imp=ui.label('IMP —').style('color:#cc802b'); match=ui.label('Awaiting inference'); ui.button('Export results',on_click=lambda:export()).classes('w-full')
            status=ui.label('Ready · bundled model loaded').classes('text-sm px-2'); quality=ui.label(str(model.get('model_status','unknown'))).classes('text-xs px-2')
        for p in pages[1:]:
            with ui.tab_panel(p):
                with ui.column().classes('panel w-full'):
                    ui.label(PAGES[pages.index(p)]).classes('text-xl font-bold'); ui.label('Reserved for the approved engineering guide. All experiments are performed in Main workspace.')
    def pause():
        nonlocal playing
        playing=False
    def error(e):
        pause(); status.set_text(str(e)); ui.notify(str(e),type='negative')
    def source_changed():
        pause(); virtual.set_visibility(source.value=='Virtual'); recorded.set_visibility(source.value=='Recorded');
        for n,q in manual:n.enable() if source.value=='Manual' else n.disable()
    def features():
        manual.clear();feature_box.clear()
        with feature_box:
            ui.label('Model feature order · floating point → signed INT8').classes('font-bold')
            for name in model['feature_names']:
                with ui.row().classes('w-full items-center no-wrap'):
                    ui.label(name.replace('_',' ')).classes('w-1/2 text-sm'); n=ui.number(value=0,format='%.9g').props('dense outlined').classes('w-1/3'); q=ui.label('—'); manual.append((n,q))
        source_changed()
    def draw():
        network.clear(); dims=[model['input_size'],*model['layer_sizes']]; topology.set_text(' → '.join(map(str,dims))+' · INT8 weights / INT32 accumulation')
        pts=[[(145+l*490/max(1,len(dims)-1),20+(j+.5)*300/n) for j in range(n)] for l,n in enumerate(dims)]
        s=['<svg viewBox="0 0 730 340" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-height:340px">']
        for l in range(len(dims)-1):
            for j,(x,y) in enumerate(pts[l+1]):
                for i,(u,v) in enumerate(pts[l]):
                    w=model['weights'][l][j][i];s.append(f'<line x1="{u}" y1="{v}" x2="{x}" y2="{y}" stroke="{"#2869a8" if w>=0 else "#cc802b"}" opacity=".4"/>')
        from html import escape
        for l,p in enumerate(pts):
            for j,(x,y) in enumerate(p):
                s.append(f'<circle cx="{x}" cy="{y}" r="{min(6,120/len(p))}" fill="#2869a8"/>')
                if l==0:s.append(f'<text x="4" y="{y+4}" font-size="10">{escape(model["feature_names"][j])}</text>')
                if l==len(dims)-1:s.append(f'<text x="{x+10}" y="{y+4}" font-size="12">{["Healthy","Damaged"][j]}</text>')
        with network:ui.html(''.join(s)+'</svg>')
    def inspect():
        try:
            l,j,i=int(layer.value)-1,int(neuron.value),int(inp.value)
            if min(l,j,i)<0:raise ValueError('Indices must be nonnegative; layer starts at 1')
            detail.set_text(f'Weight {model["weights"][l][j][i]} · bias {model["biases"][l][j]} · host trace: {last[1][l][j] if last else "Step first"}')
        except Exception as e:error(e)
    async def upload(e,is_model):
        nonlocal model,record,loaded,busy
        if busy:return
        pause();busy=True
        try:
            with TemporaryDirectory() as d:
                f=getattr(e,'file',None); name=Path(f.name if f else e.name).name; p=Path(d)/name
                p.write_bytes(await f.read() if f else e.content.read())
                if is_model:
                    model=read_model(p);loaded=False;features();draw();quality.set_text(str(model.get('model_status','unknown')));reset(force=True)
                else:
                    record=await run.io_bound(read_recording,p,ROOT/'paderborn_labels_official.csv');source.set_value('Recorded');offset.set_value(0);record_info.set_text(str(record.provenance));source_changed()
            status.set_text('Loaded '+name)
        except Exception as ex:error(ex)
        finally:busy=False
    async def connect():
        nonlocal board,firmware,loaded,last_ok,busy
        if busy:return
        pause();busy=True;loaded=False;firmware=None;last_ok=0
        def work():
            import serial
            if board:board.serial.close()
            s=serial.Serial(port.value,115200,timeout=2,write_timeout=2)
            try:b=BearingAxiBoard(s);return b,verify_firmware(b)
            except Exception:s.close();raise
        try:board,firmware=await run.io_bound(work);last_ok=time.monotonic();status.set_text('Firmware verified')
        except Exception as e:error(e)
        finally:busy=False
    async def program_model():
        nonlocal loaded,busy,last_ok
        if busy:return
        pause();loaded=False
        if not firmware:return error('Connect FPGA first')
        busy=True
        try:await run.io_bound(program,board,model);loaded=True;last_ok=time.monotonic();status.set_text('Model load acknowledged')
        except Exception as e:error(e)
        finally:busy=False
    def start():
        nonlocal playing
        playing=True
    def reset(force=False):
        nonlocal analysis,last,context,started
        if busy and not force:return
        pause();pairs.clear();values.clear();analysis=None;last=None;context={};started=time.monotonic();offset.set_value(0);sim.set_text('SIM —');imp.set_text('IMP —');match.set_text('Awaiting inference');detail.set_text('Host arithmetic inspector');
        for n,q in manual:q.set_text('—')
        for c in charts:c.options['series'][0]['data']=[];c.update()
        update_history();status.set_text('History cleared')
    def update_history():
        history.options['xAxis']['data']=list(range(1,len(pairs)+1))
        for i,s in enumerate(history.options['series']):s['data']=[(r['reference'] if i<2 else r['fpga'] or [None,None])[i%2] for r in pairs]
        history.update()
    async def step():
        nonlocal busy,analysis,last,last_ok,context
        if busy:return
        busy=True
        try:
            mode=source.value; m=model; hardware=engine.value=='Python + FPGA'; pos=int(offset.value or 0)
            if hardware and not loaded:raise ValueError('Connect and program FPGA first')
            if mode=='Manual':a=None;v=[float(n.value) for n,q in manual]
            else:
                if mode=='Virtual':a=analyze_simulation(BearingConfig(condition=condition.value,duration=.128,diameter_ratio=.2324,seed=42+len(pairs),**{k:n.value for k,n in params.items()}))
                else:
                    if record is None:raise ValueError('Open a MAT recording first')
                    a=replay_window(record,pos)
                bank=dict(zip(NAMES,extract(a.vibration,a.current,a.sample_rate_hz)));v=[float(bank[n]) for n in m['feature_names']]
            q,s,p=reference_prediction(v,m)
            if hardware:
                def work():
                    if not board.read(4)&8:raise RuntimeError('FPGA model not ready')
                    return compare(board,v,m)
                r=await run.io_bound(work);last_ok=time.monotonic()
            else:r=dict(reference=list(s),reference_class=p,fpga=None,cycles=None,match=None)
            analysis=a;last=trace(v,m);values.append(v);pairs.append(dict(r,elapsed=time.monotonic()-started));context={'mode':mode,'recording':a.provenance if a else None,'int8_inputs':list(map(int,q)),'topology':[m['input_size'],*m['layer_sizes']]}
            for (n,label),x,z in zip(manual,v,q):n.set_value(x);label.set_text(str(z))
            for c,xy in zip(charts,[(a.time,a.vibration),(a.time,a.current),(a.frequency_hz,a.vibration_amplitude),(a.frequency_hz,a.current_amplitude)] if a else [([],[])]*4):c.options['series'][0]['data']=[[float(x),float(y)] for x,y in zip(*xy)];c.update()
            if mode=='Recorded':offset.set_value(pos+8192)
            sim.set_text(f'SIM {r["reference"]} · {"Damaged" if r["reference_class"] else "Healthy"}');imp.set_text(f'IMP {r["fpga"]}' if hardware else 'IMP —');match.set_text(f'{"Exact match" if r["match"] else "Mismatch"} · {r["cycles"]} cycles' if hardware else 'Python only');update_history();status.set_text(f'{len(pairs)} windows · {sum(x["match"] is not None for x in pairs)} compared · {sum(x["match"] is False for x in pairs)} mismatches')
        except Exception as e:error(e)
        finally:busy=False
    async def tick():
        fw.set_text(f'Firmware: 0x{firmware:08X}' if firmware else 'Firmware: not connected');ack.set_text('Model: acknowledged' if loaded else 'Model: not programmed');uart.set_text('UART: recent valid response' if time.monotonic()-last_ok<3 else 'UART: inactive / idle')
        if playing and not busy:await step()
    def export():
        if busy or not pairs:return
        pause()
        with TemporaryDirectory() as d:
            p=export_plots(Path(d)/'bearing_results.zip',analysis,values,pairs,model['feature_names'],context);ui.download(p.read_bytes(),'bearing_results.zip')
    source.on_value_change(lambda _:source_changed());engine.on_value_change(lambda _:pause());tabs.on_value_change(lambda _:pause());features();draw();ui.timer(.5,tick)
ui.run(host='127.0.0.1',port=8080,reload=False,title='FBCM_35 · FPGA Neural Accelerator')

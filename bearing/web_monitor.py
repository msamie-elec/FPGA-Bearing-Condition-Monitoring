"""FBCM_35: local single-workspace NiceGUI candidate."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from dataclasses import asdict
from .train_export import INPUT_GAIN
from copy import deepcopy
from serial.tools.list_ports import comports
import numpy as np
from nicegui import ui, app, run
from .analysis import analyze_simulation
from .simulator import BearingConfig, CONDITIONS
from .advanced_features import NAMES, extract
from .model_io import read_model, reference_prediction
from .nn_inspector import trace
from .measured import read_recording, replay_window, replay_window_fits
from .recording_display import recording_fields
from .axi_application import program, compare
from host.bearing_axi_serial import BearingAxiBoard, verify_firmware
from .plot_export import export_plots
from . import project_overview, data_modelling, fpga_guide, experiments_guide, context_methodology
from . import performance, project_setup
performance.register_page(ui)
ROOT=Path(__file__).resolve().parent
MODEL=ROOT.parent/'build/bearing/topology_search/bearing_model.json'
app.add_static_files('/assets',str(ROOT/'qt_assets'))
app.add_static_files('/reference-board-evidence',str(ROOT.parent/'docs/evidence/arty_a7_2026-12-02'))
app.add_static_files('/fpga-evidence',str(ROOT.parent/'docs/evidence/fbcm20_snapshot'))
app.add_static_files('/overview-assets',str(ROOT/'overview_assets'))
CSS='''<style>body{background:#edf3f8;color:#17354d;font-family:Segoe UI,Arial,sans-serif}.nicegui-content{padding:0;gap:0}.mast{background:#153249;color:white;padding:10px 18px}.mast a{color:#c5e4ff}.workspace{display:grid;grid-template-columns:235px minmax(0,1fr) 245px;gap:10px;width:100%;align-items:start}.panel{background:white;border:1px solid #cbd9e7;border-radius:9px;padding:12px;min-width:0;gap:8px}.heading{font-size:17px;font-weight:700}.q-tab{min-height:40px}.q-field--dense .q-field__control{min-height:36px}.q-tab-panel{padding:10px}.q-btn{font-size:12px}.q-table td{font-variant-numeric:tabular-nums}@media(max-width:1000px){.workspace{grid-template-columns:200px minmax(0,1fr)}.hardware{grid-column:1/-1}}@media(max-width:650px){.workspace{grid-template-columns:1fr}} .workspace{grid-template-columns:minmax(205px,23%) minmax(0,1fr) minmax(205px,22%)} .panel .q-btn{min-height:32px} .panel{gap:7px} .panel .q-uploader{max-width:100%} .panel .q-tab{padding:0 8px} @media(max-width:1000px){.workspace{grid-template-columns:1fr 2fr}.hardware{grid-column:1/-1}} @media(max-width:650px){.workspace{grid-template-columns:1fr}} </style>'''

def model_caption(name, model):
    dims=[model['input_size'], *model['layer_sizes']]
    count=sum((a+1)*b for a,b in zip(dims,dims[1:]))
    return f"Active model: {name} · {' → '.join(map(str,dims))} · {count} parameters · ID {performance.digest(model)[:12]}"

PAGES=['Main workspace','Context & methodology','System overview','Data & modelling','FPGA & IP','Practical experiments']
ICONS=['desktop_windows','menu_book','layers','storage','memory','science']
SHELL_CSS="""<style>
body{background:#fafafa;color:#15191e;font-family:Segoe UI,Arial,sans-serif}.nicegui-content{padding:8px;gap:0}.shell{width:100%;max-width:1500px;margin:auto;border:1px solid #ddd;border-radius:20px;padding:13px;gap:12px;background:#fafafa}.mast{background:#1d3044;color:white;border-radius:13px;padding:24px 20px;min-height:119px}.nav{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px;width:100%}.nav .q-btn{height:135px;border-radius:13px;color:#15191e;font-size:22px;line-height:1.4;font-weight:600}.nav .q-btn .q-icon{font-size:32px;color:#4267a5;margin-bottom:10px}.nav .q-btn.active{background:#e2eaf6}.overview{display:grid;grid-template-columns: minmax(180px,19%) minmax(0,1fr);gap:28px;padding:20px 13px;width:100%}.work{border:1.5px solid #4267a5;background:#e7edf7;border-radius:13px;padding:26px 10px;color:#4267a5;align-items:center;justify-content:center;gap:5px}.guide{border:1.5px dashed #a1afc0;border-radius:13px;padding:18px 16px;gap:20px;align-items:center}.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;width:100%}.tiles .q-btn{background:#ebf0f6;border:1px solid #b5c5d8;border-radius:9px;min-height:88px;color:#24384d;font-size:17px}.placeholder{min-height:220px;padding:28px;width:100%;border:1px solid #d1dbe7;border-radius:12px;background:white}@media(max-width:850px){.nav{grid-template-columns:repeat(3,minmax(0,1fr))}.nav .q-btn{font-size:15px;height:95px}.overview{grid-template-columns:1fr;gap:12px}.tiles{grid-template-columns:repeat(2,1fr)}}
</style>"""

TYPOGRAPHY = """<style>
:root{--body-size:16px;--caption-size:14px;--section-size:24px;--card-size:20px;--page-size:28px}
.shell{font-family:Segoe UI,Arial,sans-serif;font-size:var(--body-size);line-height:1.5}
.shell :is(.dm-body,.pg-unified,.cm-article,.exp-detail){font-family:inherit;font-size:var(--body-size);line-height:1.55}
.shell h1{font-size:var(--page-size)!important;font-weight:700!important}
.shell h2{font-size:var(--section-size)!important;font-weight:700!important}
.shell h3,.shell .heading,.shell .exp-choice strong{font-size:var(--card-size)!important;font-weight:700!important}
.shell :is(.exp-choice small,.cm-nav a,.dm-side .q-btn,.q-btn,.q-tab__label,.q-field__native,.q-field__input,.dm-body table){font-size:var(--body-size)!important}
.shell :is(.note,figcaption,.text-xs,.q-field__label){font-size:var(--caption-size)!important}
.shell .project-setup :is(.setup-field-label,.q-field__native,.q-field__input,.q-checkbox__label,.q-uploader__title,.q-uploader__subtitle,.q-markdown,.q-markdown p,.q-markdown code,.q-item__label){font-size:var(--body-size)!important}.shell .project-setup .setup-field-label{color:inherit}.shell .text-sm{font-size:var(--body-size)!important}.shell .exp-choice small{color:#20364b}.shell .exp-choice{align-items:start}.shell .exp-nav{min-width:0}.shell .exp-detail ol{list-style:decimal outside!important;padding-left:30px!important}.shell .exp-detail ul{list-style:disc outside!important;padding-left:24px!important}.shell .exp-detail li{display:list-item!important}.shell .nav .q-btn{font-weight:700}.shell .network-diagram svg{min-width:700px}.shell .q-btn{white-space:normal}
</style>"""

@ui.page('/')
def page():
    ui.add_head_html(CSS + SHELL_CSS + project_overview.CSS + data_modelling.CSS + fpga_guide.CSS + experiments_guide.CSS + context_methodology.CSS + TYPOGRAPHY + """<style>.execution-controls{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;width:100%}.execution-controls .q-btn{min-width:0;padding:4px 0;font-size:clamp(10px,1vw,14px)!important}.execution-controls .q-btn__content{white-space:nowrap}.shell .panel{min-width:0;overflow-wrap:anywhere}html{overflow-y:scroll;scrollbar-gutter:stable}.shell{box-sizing:border-box}.nav .q-btn{color:#24466f!important}.workspace{align-items:stretch;grid-template-columns:minmax(205px,17%) minmax(0,1fr) minmax(220px,18%)}.workspace>.panel{height:100%;box-sizing:border-box}.network-diagram{width:100%;min-width:0;overflow-x:auto}.network-diagram svg circle[data-pick]:hover{stroke:#163e75;stroke-width:3;filter:drop-shadow(0 0 3px #739ed2)}.network-diagram svg g.synapse:hover line.visible{stroke:#175ac0;stroke-width:4;opacity:1}.network-diagram svg rect[data-feature]:hover{fill:#c9dff5;stroke:#2869a8;stroke-width:1.5}.network-diagram svg{display:block;width:100%;height:auto}.panel .q-tab-panel{padding:4px}.panel .q-uploader{min-height:65px}.panel .q-uploader__list{min-height:0;padding:0}@media(max-width:1000px){.workspace{grid-template-columns:1fr 2fr}}@media(max-width:650px){.workspace{grid-template-columns:1fr}}</style>""")
    model=read_model(MODEL); board=None; firmware=None; loaded=False; last_ok=0; busy=False; playing=False; record=None; analysis=None; pairs=[]; values=[]; manual=[]; last=None; context={}; started=time.monotonic()
    performance_token=performance.new_session()
    model_name=MODEL.name
    buttons=[]; feature_charts=[]; live_plots={}; diagram=None
    plot_host=ui.element("div").style("height:0;width:0;overflow:visible")
    with ui.column().classes('shell').style('max-width:1800px;width:100%;box-sizing:border-box'):
        with ui.row().classes('mast w-full items-center flex-wrap').style('min-height:72px;padding:12px 20px'):
            ui.icon('memory').style('font-size:38px')
            with ui.column().classes('gap-1 flex-1'):
                ui.label('FPGA NEURAL ACCELERATOR').style('font-size:25px;font-weight:700')
                ui.label('Industrial application · Bearing condition monitoring').style('font-size:17px;color:#c3d2e2')
            with ui.column().classes('gap-1 items-end'):
                with ui.row().classes('items-center gap-2'):
                    ui.link('GitHub',project_setup.REPO,new_tab=True)
                    ui.button('Licence',on_click=project_setup.licence).props('flat dense no-caps color=white')
        with ui.element('div').classes('nav'):
            for i,(name,icon) in enumerate(zip(PAGES,ICONS)):
                buttons.append(ui.button(name,icon=icon,on_click=lambda i=i:select(i)).props('flat stack no-caps').style('height:78px;font-size:16px'))
        with ui.column().classes('w-full gap-1') as workspace_page:
            with ui.element('div').classes('workspace'):
                with ui.column().classes('panel'):
                    ui.label('01 · Input source').classes('heading')
                    source=ui.select(['Virtual','Recorded','Manual'],value='Virtual').props('dense outlined').classes('w-full')
                    with ui.column().classes('w-full gap-1') as virtual:
                        ui.image('/assets/experiment_rig.svg').props('fit=contain').style('height:120px')
                        condition=ui.select(list(CONDITIONS),value='healthy',label='Condition').props('dense outlined').classes('w-full')
                        params={}
                        for key,label,val,lo,hi,inc in [('rpm','RPM',1500,300,3600,50),('load','Load',1,.1,2,.1),('severity','Severity',0,0,1,.05),('noise','Noise',.05,0,1,.05)]:
                            n=ui.number(label,value=val,min=lo,max=hi,step=inc).props('dense outlined').classes('w-full'); params[key]=n
                            slider=ui.slider(min=lo,max=hi,step=inc,value=val).classes('w-full'); slider.bind_value(n)
                        fault_image=ui.image('/assets/rig_healthy.svg').props('fit=contain').classes('w-full').style('height:120px')
                        fault_caption=ui.label('Healthy bearing · no selected damage').classes('text-sm')
                        def show_fault():
                            fault_image.set_source('/assets/rig_'+condition.value+'.svg')
                            fault_caption.set_text({'healthy':'Healthy bearing · no selected damage','inner':'Inner race damage','outer':'Outer race damage','ball':'Rolling element damage','cage':'Cage damage'}[condition.value])
                        condition.on_value_change(lambda _:show_fault())
                    with ui.column().classes('w-full gap-1') as recorded:
                        mat_upload=ui.upload(label='Open / replace MAT recording',auto_upload=True,on_upload=lambda e:upload(e,False)).props('accept=.mat').classes('w-full')
                        ui.label('Active recording').classes('font-bold')
                        record_info=ui.label('No recording loaded').classes('text-sm break-all')
                        ui.button('Remove recording',on_click=lambda:remove_recording()).props('flat no-caps').classes('w-full')
                        ui.label('Only the active recording is used for inference.').classes('text-xs')
                        with ui.column().classes('w-full gap-2') as recording_details:
                            ui.image('/assets/experiment_rig.svg').props('fit=contain').classes('w-full')
                            ui.label('Representative test rig · schematic').classes('text-xs')
                            ui.label('Experimental operating conditions').classes('heading')
                            with ui.column().classes('w-full gap-1') as recording_values:
                                pass
                            ui.label('Fixed by the recording. Select another MAT file to change operating conditions.').classes('text-xs')
                        recording_details.set_visibility(False)
                        offset=ui.number('Next window start sample',value=0,min=0,step=8192).props('dense outlined').classes('w-full')
                    ui.label('Manual inputs are edited in Features.').classes('text-xs').bind_visibility_from(source,'value',lambda v:v=='Manual')
                    ui.link('Official dataset','https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter',new_tab=True)
                with ui.column().classes('panel'):
                    ui.label('02 · Neural accelerator').classes('heading')
                    with ui.tabs().classes('w-full') as inner:
                        nt=ui.tab('Neural network'); st=ui.tab('Signals / FFT'); ft=ui.tab('Features')
                    with ui.tab_panels(inner,value=nt).classes('w-full'):
                        with ui.tab_panel(nt):
                            with ui.row().classes('w-full no-wrap items-stretch gap-2'):
                                network=ui.element('div').classes('flex-1 min-w-0 network-diagram')
                                with ui.column().classes('gap-2').style('width:18%;min-width:105px'):
                                    score_cards=[]
                                    for title,color in [('SIM / Python','#2869a8'),('IMP / FPGA','#cc802b')]:
                                        with ui.column().classes('w-full gap-1').style(f'border:1px solid {color};border-radius:7px;padding:8px'):
                                            ui.label(title).style(f'color:{color};font-weight:600')
                                            ui.label('Healthy solid · damaged dashed').classes('text-xs')
                                            label=ui.label('Awaiting inference').classes('text-xs')
                                            chart=ui.echart({'animation':False,'grid':{'left':5,'right':5,'top':8,'bottom':8},'xAxis':{'type':'category','show':False},'yAxis':{'type':'value','show':False,'scale':True},'series':[{'type':'line','data':[],'showSymbol':True,'symbolSize':4,'color':color},{'type':'line','data':[],'showSymbol':True,'symbolSize':4,'lineStyle':{'type':'dashed'},'color':color}]}).classes('w-full h-24')
                                            score_cards.append((label,chart)); ui.button('Enlarge',on_click=lambda c=chart,t=title:enlarge(c,t)).props('flat no-caps')
                            topology=ui.label('').classes('text-sm font-medium'); detail=ui.label('Host arithmetic inspector').classes('text-sm')
                            with ui.row().classes('w-full items-center'):
                                layer=ui.number('Layer (1-based)',value=1,min=1,step=1).props('dense').classes('w-28'); neuron=ui.number('Neuron',value=0,min=0,step=1).props('dense').classes('w-24'); inp=ui.number('Input',value=0,min=0,step=1).props('dense').classes('w-24'); ui.button('Inspect',on_click=lambda:inspect())
                            history=ui.echart({'animation':False,'grid':{'top':12,'bottom':40,'left':48,'right':12},'legend':{'bottom':0,'data':['SIM healthy','SIM damaged','IMP healthy','IMP damaged']},'tooltip':{'trigger':'axis'},'xAxis':{'type':'category'},'yAxis':{'type':'value','name':'Score'},'series':[{'name':n,'type':'line','showSymbol':True,'symbolSize':4,'data':[],'lineStyle':{'type':'dashed' if i>=2 else 'solid'},'color':['#2869a8','#19856b','#cc802b','#a34d85'][i]} for i,n in enumerate(['SIM healthy','SIM damaged','IMP healthy','IMP damaged'])]}).classes('w-full h-64')
                            ui.button('Enlarge scores',on_click=lambda:enlarge(history,'Inference scores')).props('flat no-caps')
                        with ui.tab_panel(st):
                            charts=[]
                            for name,xname in [('Vibration','Time (s)'),('Motor current','Time (s)'),('Vibration FFT','Hz'),('Current FFT','Hz')]:
                                charts.append(ui.echart({'animation':False,'title':{'text':name,'textStyle':{'fontSize':13}},'grid':{'top':30,'bottom':35,'left':65,'right':20},'xAxis':{'type':'value','name':xname,'nameLocation':'middle','nameGap':22},'yAxis':{'type':'value'},'series':[{'type':'line','showSymbol':True,'symbolSize':4,'data':[]}]}).classes('w-full h-40'))
                                ui.button('Enlarge '+name,on_click=lambda c=charts[-1],t=name:enlarge(c,t)).props('flat no-caps')
                        with ui.tab_panel(ft):
                            feature_box=ui.column().classes('w-full gap-1')
                            feature_history=ui.column().classes('w-full gap-2')
                with ui.column().classes('panel hardware'):
                    ui.label('03 · FPGA setup').classes('heading'); ui.image('/assets/board.svg').props('fit=contain').style('height:90px')
                    fw=ui.label('Firmware: not connected'); ack=ui.label('Model: not programmed'); uart=ui.label('UART: inactive'); port=ui.input('Serial port',value=next((p.device for p in comports() if p.vid==0x0403),next((p.device for p in comports()),''))).props('dense outlined').classes('w-full')
                    ui.button('Discover ports',on_click=lambda:discover_ports()).classes('w-full'); ui.button('Connect FPGA',on_click=lambda:connect()).classes('w-full'); model_upload=ui.upload(label='Load / replace model JSON',auto_upload=True,on_upload=lambda e:upload(e,True)).props('accept=.json').classes('w-full'); active_model_label=ui.label(model_caption(model_name, model)).classes('w-full text-sm break-all'); ui.button('Program model',on_click=lambda:program_model()).classes('w-full')
                    ui.separator(); ui.label('04 · Execution').classes('heading'); engine=ui.select(['Python only','Python + FPGA'],value='Python only').props('dense outlined').classes('w-full')
                    ui.button('Run',on_click=lambda:start()).classes('w-full');
                    with ui.element('div').classes('execution-controls'):
                        ui.button('Pause',on_click=lambda:pause()).classes('w-full');ui.button('Step',on_click=lambda:step()).classes('w-full');ui.button('Reset',on_click=lambda:reset()).classes('w-full')
                    sim=ui.label('SIM —').style('color:#2869a8'); imp=ui.label('IMP —').style('color:#cc802b'); match=ui.label('Awaiting inference'); ui.button('Export results',on_click=lambda:export()).classes('w-full')
                    ui.button('Performance & validation',icon='open_in_new',on_click=lambda:ui.navigate.to('/performance/'+performance_token,new_tab=True)).classes('w-full')
            status=ui.label('Ready · bundled model loaded').classes('text-sm px-2'); quality=ui.label(str(model.get('model_status','unknown'))).classes('text-xs px-2')
            ui.separator().classes('w-full').style('margin-top:12px')
            ui.label('Developed by Dr Mohammad Samie').classes('w-full text-center').style('color:#60748a;font-size:13px;padding:7px 0 4px;letter-spacing:0.2px')
        with ui.column().classes('w-full') as overview_page:
            project_overview.render()
        with ui.column().classes('w-full') as context_page:
            context_methodology.render()
        with ui.column().classes('w-full') as data_page:
            data_modelling.render()
        with ui.column().classes('w-full') as fpga_page:
            fpga_guide.render()
            with ui.column().classes('w-full project-setup'):
                project_setup.render(lambda:select(0))
        with ui.column().classes('w-full') as guide_page:
            experiments_guide.render()
    def discover_ports():
        ports=list(comports()); devices=[p.device for p in ports]
        if len(devices)==1:port.set_value(devices[0])
        elif port.value not in devices:port.set_value(next((p.device for p in ports if p.vid==0x0403),''))
        ui.notify('Available ports: '+(', '.join(devices) or 'none'))
    def enlarge(chart,title):
        if chart.id in live_plots:return
        options=deepcopy(chart.options)
        options['tooltip']={'trigger':'axis'}
        options['dataZoom']=[{'type':'inside'},{'type':'slider','bottom':8}]
        options['grid']={'left':85,'right':35,'top':55,'bottom':100}
        options['title']={'text':title}
        if 'legend' in options:options['legend']['bottom']=40
        for axis in ('xAxis','yAxis'):options[axis]['show']=True
        with plot_host, ui.card().style('position:fixed;left:25vw;top:15vh;width:52vw;height:65vh;min-width:320px;min-height:250px;max-width:95vw;max-height:90vh;resize:both;overflow:hidden;z-index:5000;display:flex;flex-direction:column;gap:4px') as window:
            with ui.row().classes('w-full items-center justify-between').style('cursor:move;touch-action:none') as handle:
                ui.label(title+' · live').classes('heading')
                def close():
                    live_plots.pop(chart.id,None);window.delete()
                ui.button(icon='close',on_click=close).props('flat round dense')
            ui.label('Drag title to move · resize bottom-right · scroll or use slider to zoom')
            enlarged=ui.echart(options).style('width:100%;flex:1;min-height:0')
        live_plots[chart.id]=(chart,enlarged,window)
        ui.run_javascript(f"""(()=>{{
          const h=document.getElementById('c{handle.id}'), w=document.getElementById('c{window.id}');
          if(!h||!w)return;
          const sheet=document.createElement('style');document.head.appendChild(sheet);
          sheet.sheet.insertRule('#c{window.id} {{}}',0);
          const geometry=sheet.sheet.cssRules[0].style;
          const save=()=>{{const r=w.getBoundingClientRect();for(const [k,v] of Object.entries({{left:r.left,top:r.top,width:r.width,height:r.height}}))geometry.setProperty(k,v+'px','important');}};
          h.addEventListener('pointerdown',e=>{{
            if(e.target.closest('button')||e.button!==0)return;
            e.preventDefault();const r=w.getBoundingClientRect(),dx=e.clientX-r.left,dy=e.clientY-r.top;
            h.setPointerCapture(e.pointerId);
            h.onpointermove=m=>{{geometry.setProperty('left',Math.max(0,Math.min(innerWidth-80,m.clientX-dx))+'px','important');geometry.setProperty('top',Math.max(0,Math.min(innerHeight-40,m.clientY-dy))+'px','important');}};
            h.onpointerup=h.onpointercancel=()=>{{h.onpointermove=null;}};
          }});
          const observer=new MutationObserver(()=>{{if(!w.isConnected){{sheet.remove();observer.disconnect();}}}});
          observer.observe(document.body,{{childList:true,subtree:true}});
        }})()""")
    def refresh_live_plots():
        for original,enlarged,window in list(live_plots.values()):
            # Merge only changing data; leave browser-owned dataZoom untouched.
            enlarged.run_chart_method('setOption', {'series':[{'data':deepcopy(x['data'])} for x in original.options['series']], **({'xAxis':{'data':deepcopy(original.options['xAxis']['data'])}} if 'data' in original.options['xAxis'] else {})})
    def attach_zoom(chart,title):
        chart.on('click',lambda:enlarge(chart,title))
        ui.button('Enlarge '+title,icon='open_in_full',on_click=lambda:enlarge(chart,title)).props('flat no-caps')
    def select(i):
        pause()
        for j,b in enumerate(buttons):
            b.classes(add='active' if i==j else '',remove='active' if i!=j else '')
        workspace_page.set_visibility(i==0)
        overview_page.set_visibility(i==2)
        context_page.set_visibility(i==1)
        data_page.set_visibility(i==3)
        fpga_page.set_visibility(i==4)
        guide_page.set_visibility(i==5)
    def pause():
        nonlocal playing
        playing=False
    def error(e):
        pause(); status.set_text(str(e)); ui.notify(str(e),type='negative')
    def source_changed():
        performance.boundary(performance_token)
        pause(); virtual.set_visibility(source.value=='Virtual'); recorded.set_visibility(source.value=='Recorded');
        for n,q in manual:n.enable() if source.value=='Manual' else n.disable()
        if source.value=='Manual':inner.set_value(ft)
    def features():
        manual.clear();feature_box.clear()
        with feature_box:
            ui.label('Model feature order · floating point → signed INT8').classes('font-bold')
            for name in model['feature_names']:
                with ui.row().classes('w-full items-center no-wrap'):
                    ui.label(name.replace('_',' ')).classes('w-1/2 text-sm'); n=ui.number(value=0,format='%.9g').props('dense outlined').classes('w-1/3'); q=ui.label('—'); manual.append((n,q))
        for c in feature_charts:
            entry=live_plots.pop(c.id,None)
            if entry:entry[2].delete()
        feature_history.clear(); feature_charts.clear()
        with feature_history:
            for name in model['feature_names']:
                c=ui.echart({'animation':False,'title':{'text':name.replace('_',' ')},'grid':{'left':70,'right':20,'top':35,'bottom':30},'xAxis':{'type':'category'},'yAxis':{'type':'value','scale':True},'series':[{'type':'line','data':[],'showSymbol':True}]}).classes('w-full h-40')
                feature_charts.append(c);attach_zoom(c,name)
        source_changed()
    def draw():
        nonlocal diagram
        dims=[model['input_size'],*model['layer_sizes']]; topology.set_text(' → '.join(map(str,dims))+' · INT8 weights / INT32 accumulation')
        height=max(400, max(dims)*20+40)
        labels=[n.replace('_',' ') for n in model['feature_names']]
        left=max(350, max(map(len,labels))*8+28)
        width=max(850,left+len(dims)*145+105)
        pts=[[(left+l*(width-left-115)/max(1,len(dims)-1),20+(j+.5)*(height-40)/n) for j in range(n)] for l,n in enumerate(dims)]
        s=[f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Neural network topology">']
        for l in range(len(dims)-1):
            for j,(x,y) in enumerate(pts[l+1]):
                for i,(u,v) in enumerate(pts[l]):
                    w=model['weights'][l][j][i];s.append(f'<g class="synapse"><line class="visible" pointer-events="none" x1="{u}" y1="{v}" x2="{x}" y2="{y}" stroke="{"#2869a8" if w>=0 else "#cc802b"}" stroke-width="{1+abs(w)/64}" opacity=".55"/><line x1="{u}" y1="{v}" x2="{x}" y2="{y}" stroke="transparent" stroke-width="10" data-pick="{l+1},{j},{i}" style="cursor:pointer"/></g>')
        from html import escape
        for l,p in enumerate(pts):
            for j,(x,y) in enumerate(p):
                s.append(f'<circle cx="{x}" cy="{y}" data-pick="{max(1,l)},{j if l else 0},{j if not l else 0}" style="cursor:pointer" r="{min(9, (height-40)/len(p)*.32)}" fill="{('#19856b' if last[0][l][j]>0 else '#aab8c6') if last else '#2869a8'}"/>')
                if l==0:s.append(f'<text x="{left-16}" y="{y+5}" text-anchor="end" font-size="15">{escape(labels[j])}</text>')
                if l==len(dims)-1:s.append(f'<text x="{x+15}" y="{y+5}" font-size="16">{["Healthy","Damaged"][j]}</text>')
        for j,(x,y) in enumerate(pts[0]):
            data=[r[j] for r in values[-80:]]
            if data:
                lo,hi=min(data),max(data); span=max(hi-lo,1e-12)
                points=' '.join(f'{8+k*90/max(1,len(data)-1)},{y+10-20*(v-lo)/span}' for k,v in enumerate(data))
                s.append(f'<rect x="4" y="{y-13}" width="100" height="26" fill="#edf3f8" data-feature="{j}" style="cursor:pointer"/><polyline points="{points}" fill="none" stroke="#2869a8" pointer-events="none"/>')
        content=''.join(s)+'</svg>'
        if diagram is None:
            with network:
                import inspect as signature_inspect
                kwargs={'sanitize':False} if 'sanitize' in signature_inspect.signature(ui.html).parameters else {}
                diagram=ui.html(content, **kwargs).classes('w-full')
                diagram.on('click',pick,js_handler="(e) => {const t=e.target.closest('[data-pick],[data-feature]'); if(t) emit({pick:t.dataset.pick,feature:t.dataset.feature});}")
        else:
            diagram.set_content(content)
    def pick(e):
        if e.args.get('feature') is not None:
            i=int(e.args['feature']);enlarge(feature_charts[i],model['feature_names'][i]);return
        l,j,i=map(int,e.args['pick'].split(','));layer.set_value(l);neuron.set_value(j);inp.set_value(i);inspector_limits();inspect()
    def inspector_limits():
        l=max(1,min(len(model['weights']),int(layer.value or 1)))
        layer.props(f'max={len(model["weights"])}'); layer.set_value(l)
        w=model['weights'][l-1]
        j=max(0,min(len(w)-1,int(neuron.value or 0)))
        neuron.props(f'max={len(w)-1}');neuron.set_value(j)
        inp.props(f'max={len(w[j])-1}');inp.set_value(max(0,min(len(w[j])-1,int(inp.value or 0))))
    def inspect():
        try:
            l,j,i=int(layer.value)-1,int(neuron.value),int(inp.value)
            if not (0<=l<len(model['weights']) and 0<=j<len(model['weights'][l]) and 0<=i<len(model['weights'][l][j])):
                detail.set_text('Invalid selection — choose a valid layer, neuron and input.');return
            detail.set_text(f'Layer {l+1} · neuron {j} · input {i} · input activation {last[0][l][i] if last else "Step first"} · Weight {model["weights"][l][j][i]} · bias {model["biases"][l][j]} · host trace: {last[1][l][j] if last else "Step first"}')
        except Exception as e:error(e)
    def clear_recording():
        nonlocal record
        record=None
        reset(force=True)
        record_info.set_text('No recording loaded')
        recording_values.clear()
        recording_details.set_visibility(False)
        refresh_live_plots()
    def remove_recording():
        if busy:
            ui.notify('Wait for the current operation to finish',type='warning');return
        clear_recording();mat_upload.reset();status.set_text('Recording removed')
    async def upload(e,is_model):
        nonlocal model,record,loaded,busy,last,model_name
        if busy:
            (model_upload if is_model else mat_upload).reset()
            ui.notify('Wait for the current operation to finish, then retry upload',type='warning');return
        pause();busy=True
        try:
            if not is_model:clear_recording()
            with TemporaryDirectory() as d:
                f=getattr(e,'file',None); name=Path(f.name if f else e.name).name; p=Path(d)/name
                p.write_bytes(await f.read() if f else e.content.read())
                if is_model:
                    model=read_model(p);model_name=name;loaded=False;last=None;values.clear();pairs.clear();features();inspector_limits();reset(force=True);quality.set_text(str(model.get('model_status','unknown')))
                else:
                    record=await run.io_bound(read_recording,p,ROOT/'paderborn_labels_official.csv');source.set_value('Recorded');offset.set_value(0);record_info.set_text(name+' · '+record.provenance['bearing_id']);source_changed()
                    recording_values.clear()
                    with recording_values:
                        for label, value in recording_fields(record.provenance):
                            with ui.row().classes('w-full items-center justify-between gap-1').style('border-bottom:1px solid #e5eaf0;padding:5px 0'):
                                ui.label(label).classes('text-sm')
                                ui.label(value).classes('text-sm font-bold')
                    recording_details.set_visibility(True)
            if is_model:active_model_label.set_text(model_caption(model_name, model))
            status.set_text('Loaded '+name)
        except Exception as ex:
            if not is_model:clear_recording()
            error(ex)
        finally:
            (model_upload if is_model else mat_upload).reset()
            busy=False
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
        if busy:return
        if source.value=='Recorded' and record is None:return error('Open a MAT recording first')
        playing=True
    def reset(force=False):
        nonlocal analysis,last,context,started
        if busy and not force:return
        performance.boundary(performance_token)
        pause();pairs.clear();values.clear();analysis=None;last=None;context={};started=time.monotonic();offset.set_value(0);sim.set_text('SIM —');imp.set_text('IMP —');match.set_text('Awaiting inference');detail.set_text('Host arithmetic inspector');
        for n,q in manual:q.set_text('—')
        for c in charts:c.options['series'][0]['data']=[];c.update()
        draw();update_history();status.set_text('History cleared')
    def update_history():
        history.options['xAxis']['data']=list(range(1,len(pairs)+1))
        for i,s in enumerate(history.options['series']):s['data']=[(r['reference'] if i<2 else r['fpga'] or [None,None])[i%2] for r in pairs]
        history.update()
        for j,c in enumerate(feature_charts):
            c.options['xAxis']['data']=list(range(1,len(values)+1));c.options['series'][0]['data']=[v[j] for v in values];c.update()
        for k,(label,chart) in enumerate(score_cards):
            key='reference' if k==0 else 'fpga'
            result=pairs[-1].get(key) if pairs else None
            label.set_text(str(result) if result is not None else 'Awaiting inference')
            chart.options['xAxis']['data']=list(range(len(pairs)))
            for j,series in enumerate(chart.options['series']):series['data']=[r[key][j] if r.get(key) is not None else None for r in pairs]
            chart.update()
    async def step():
        nonlocal busy,analysis,last,last_ok,context,loaded
        if busy:return
        busy=True
        hardware_attempted=False
        try:
            t0=time.perf_counter(); cfg=None; mode=source.value; m=model; hardware=engine.value=='Python + FPGA'; pos=int(offset.value or 0)
            if hardware and not loaded:raise ValueError('Connect and program FPGA first')
            if mode=='Manual':a=None;v=[float(n.value) for n,q in manual]
            else:
                if mode=='Virtual':
                    cfg=BearingConfig(condition=condition.value,duration=.128,diameter_ratio=.2324,seed=42+len(pairs),**{k:n.value for k,n in params.items()});a=analyze_simulation(cfg)
                else:
                    if record is None:raise ValueError('Open a MAT recording first')
                    if not replay_window_fits(record,pos):
                        pause();status.set_text('End of recording — Reset to replay from the beginning');return
                    a=replay_window(record,pos)
                bank=dict(zip(NAMES,extract(a.vibration,a.current,a.sample_rate_hz)));v=[float(bank[n]) for n in m['feature_names']]
            t1=time.perf_counter();q,s,p=reference_prediction(v,m); python_ms=(time.perf_counter()-t1)*1000
            uart_ms=None
            if hardware:
                def work():
                    if not board.read(4)&8:raise RuntimeError('FPGA model not ready')
                    return compare(board,v,m)
                hardware_attempted=True
                t2=time.perf_counter();r=await run.io_bound(work);uart_ms=(time.perf_counter()-t2)*1000;hardware_attempted=False;last_ok=time.monotonic()
            else:r=dict(reference=list(s),reference_class=p,fpga=None,cycles=None,match=None)
            end_ms=(time.perf_counter()-t0)*1000;analysis=a;last=trace(v,m);values.append(v);draw();pairs.append(dict(r,elapsed=time.monotonic()-started));context={'mode':mode,'recording':a.provenance if a else None,'int8_inputs':list(map(int,q)),'topology':[m['input_size'],*m['layer_sizes']]}
            raw=np.rint((np.asarray(v)-np.asarray(m['feature_center']))/np.asarray(m['feature_scale'])*INPUT_GAIN)
            reconstructed=np.asarray(q)*np.asarray(m['feature_scale'])/INPUT_GAIN+np.asarray(m['feature_center'])
            meta=dict(context,model_name=model_name,model_hash=performance.digest(m),model_status=m.get('model_status'),feature_names=m['feature_names'],features=v,virtual=asdict(cfg) if cfg else None,execution='Python + FPGA' if hardware else 'Python only',firmware=f'0x{firmware:08X}' if hardware and firmware else None,model_acknowledged=bool(hardware and loaded),port=port.value if hardware else None,clock_hz=100000000 if hardware else None,recording_fields=recording_fields(a.provenance) if mode=='Recorded' else None,quantization_error=(np.asarray(v)-reconstructed).tolist(),input_clipped=int(np.sum((raw < -128)|(raw > 127))),output_clipped=sum(x['shifted'] < -128 or x['shifted'] > 127 for x in last[1][-1]),activations=last[0][1:],python_ms=python_ms,hardware_transaction_ms=uart_ms,end_to_end_ms=end_ms)
            performance.publish(performance_token,pairs[-1],meta)
            for (n,label),x,z in zip(manual,v,q):n.set_value(x);label.set_text(str(z))
            for c,xy in zip(charts,[(a.time,a.vibration),(a.time,a.current),(a.frequency_hz,a.vibration_amplitude),(a.frequency_hz,a.current_amplitude)] if a else [([],[])]*4):c.options['series'][0]['data']=[[float(x),float(y)] for x,y in zip(*xy)];c.update()
            if mode=='Recorded':offset.set_value(pos+8192)
            sim.set_text(f'SIM {r["reference"]} · {"Damaged" if r["reference_class"] else "Healthy"}');imp.set_text(f'IMP {r["fpga"]} · '+('Damaged' if r['class'] else 'Healthy') if hardware else 'IMP —');match.set_text(f'{"Exact match" if r["match"] else "Mismatch"} · {r["cycles"]} cycles' if hardware else 'Python only');update_history();status.set_text(f'{len(pairs)} windows · {sum(x["match"] is not None for x in pairs)} compared · {sum(x["match"] is False for x in pairs)} mismatches')
            if mode=='Recorded' and not replay_window_fits(record,pos+8192):
                pause();status.set_text(f'{len(pairs)} windows · End of recording — Reset to replay')
        except Exception as e:
            if hardware_attempted:
                loaded=False;last_ok=0
            error(e)
        finally:busy=False
    async def tick():
        fw.set_text(f'Firmware: 0x{firmware:08X}' if firmware else 'Firmware: not connected');ack.set_text('Model: acknowledged' if loaded else 'Model: not programmed');uart.set_text('UART: recent valid response' if time.monotonic()-last_ok<3 else 'UART: inactive / idle')
        if playing and not busy:await step()
        refresh_live_plots()
    def export():
        if busy or not pairs:return
        pause()
        with TemporaryDirectory() as d:
            p=export_plots(Path(d)/'bearing_results.zip',analysis,values,pairs,model['feature_names'],context);ui.download(p.read_bytes(),'bearing_results.zip')
    source.on_value_change(lambda _:source_changed());engine.on_value_change(lambda _:(pause(),performance.boundary(performance_token)));features();inspector_limits();draw();select(0);ui.timer(.5,tick)
    for c,t in zip(charts,['Vibration','Motor current','Vibration FFT','Current FFT']):c.on('click',lambda c=c,t=t:enlarge(c,t))
    history.on('click',lambda:enlarge(history,'Inference scores'))
    for (label,c),t in zip(score_cards,['Python scores','FPGA scores']):c.on('click',lambda c=c,t=t:enlarge(c,t))
if __name__=='__main__':
    ui.run(host='127.0.0.1',port=int(__import__('os').environ.get('FBCM_PORT','8080')),reload=False,show=True,title='FBCM_62 · FPGA Bearing Condition Monitoring')

from nicegui import ui
from .simulator import CONDITIONS
from .web_experiment import evaluate

CSS='''<style>
body{background:#edf3f8;color:#17354d;font-family:Segoe UI,Arial,sans-serif;margin:0}.nicegui-content{padding:0!important;gap:0!important;height:100dvh;overflow:hidden}.mast{background:#153249;color:white;padding:9px 18px;min-height:60px}.mast a{color:#c5e4ff}.masttitle{font-size:24px;font-weight:750;line-height:1.2}.top-tabs{height:44px;min-height:44px;background:#e4edf6}.workspace{flex:1;min-height:0;width:100%;overflow:hidden}.workspace>.q-panel,.workspace .q-tab-panel{height:100%;min-height:0}.workspace .q-tab-panel{padding:10px;overflow:auto}.guidegrid{display:grid;grid-template-columns:320px minmax(0,1fr);gap:10px;height:100%;min-height:0}.panel{background:white;border:1px solid #cbd9e7;border-radius:10px;padding:12px;min-width:0;min-height:0;overflow:auto}.navpanel{display:flex;flex-direction:column;gap:6px}.navcard{border:1px solid #d6e1ec;border-radius:8px;padding:7px;cursor:pointer;min-height:78px;display:flex;align-items:center;gap:10px;flex-shrink:0;background:#f9fbfd}.navcard:hover,.navcard:focus-visible{background:#edf5ff;outline:2px solid #6799d7}.navcard.selected{background:#e1edff;border-color:#377ac5}.navtitle{font-size:15px;font-weight:700;line-height:1.25}.navdesc{font-size:13px;line-height:1.3}.thumb{width:78px;height:62px;flex:none}.article{font-size:14px;line-height:1.45}.article li{margin:5px 0}.pagetitle{font-size:24px;font-weight:750;line-height:1.25;background:#dceafa;border-radius:6px;padding:8px 12px;width:100%}.objective{background:#eef5fc;border-radius:6px;padding:9px 12px;width:100%;font-size:14px}.exgrid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.55fr);gap:10px;width:100%;align-items:start}.technical{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;width:100%}.tile{border:1px solid #cbd9e7;border-radius:8px;padding:9px;min-width:0;background:#f9fbfd}.tiletitle{font-size:16px;font-weight:700;color:#164d83;margin-bottom:4px}.compactchart{height:160px;width:100%}.plotgrid{display:grid;grid-template-columns:1fr 1fr;gap:5px;width:100%}.featuretable{font-size:13px;border-collapse:collapse;width:100%}.featuretable td,.featuretable th{padding:3px 5px;border-bottom:1px solid #dce5ef;text-align:left}.featuretable td:nth-child(n+2){text-align:right;font-variant-numeric:tabular-nums}.q-field--dense .q-field__control{min-height:36px}.controls{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;width:100%}.controls>*{min-width:0}.navheading{font-size:20px;font-weight:750}.q-tab{min-height:40px}math{font-size:19px} @media(max-width:1200px){.guidegrid{grid-template-columns:270px minmax(0,1fr)}.technical{grid-template-columns:1fr 1fr}.exgrid{grid-template-columns:1fr}.controls{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:760px){.guidegrid{grid-template-columns:1fr;height:auto}.technical,.plotgrid{grid-template-columns:1fr}.masttitle{font-size:18px}.navpanel{max-height:360px}.workspace .q-tab-panel{overflow:auto}}
</style>'''

def tile(title):
    box=ui.column().classes('tile w-full gap-1')
    with box: ui.label(title).classes('tiletitle')
    return box

def network_svg(model):
    dims=[model['input_size'],*model['layer_sizes']]; pts=[[(30+120*l/max(1,len(dims)-1),12+(j+.5)*116/n) for j in range(n)] for l,n in enumerate(dims)]
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 290 145" style="width:100%;height:120px">']
    for a,b in zip(pts,pts[1:]):
        for x,y in a:
            for u,v in b:s.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="#a8b9cc" stroke-width=".8"/>')
    for l,p in enumerate(pts):
        for x,y in p:s.append(f'<circle cx="{x}" cy="{y}" r="{min(5,45/len(p))}" fill="{["#286ca8","#788cb7","#19866b"][min(l,2)]}"/>')
    return ''.join(s)+'</svg>'

def experiment_one(model):
    ui.label('Investigate how speed, load, fault location, severity and noise affect synthetic signals, extracted features and classification. No FPGA is required.').classes('objective')
    with ui.element('div').classes('technical'):
        with tile('Motor and rolling bearing'):
            ui.image('/assets/experiment_rig.svg').props('fit=contain').style('height:120px;width:100%')
            ui.label('Equipment illustration · not a live sensor').classes('text-xs')
        with tile('Signal features'):
            ui.html('<math display="block"><msub><mi>x</mi><mi>RMS</mi></msub><mo>=</mo><msqrt><mrow><mfrac><mn>1</mn><mi>N</mi></mfrac><mo>∑</mo><msubsup><mi>x</mi><mi>n</mi><mn>2</mn></msubsup></mrow></msqrt></math><math display="block"><mi>CF</mi><mo>=</mo><mfrac><mrow><mi>max</mi><mo>|</mo><msub><mi>x</mi><mi>n</mi></msub><mo>|</mo></mrow><msub><mi>x</mi><mi>RMS</mi></msub></mfrac></math>')
            ui.label('Host extracts vibration and current features; only encoded features enter the NN.').classes('text-xs')
        with tile('Bundled INT8 neural network'):
            ui.html(network_svg(model));ui.label(' → '.join(map(str,[model['input_size'],*model['layer_sizes']]))+' · Healthy / Damaged').classes('text-sm font-bold')
    with ui.element('div').classes('exgrid'):
        with tile('Procedure'):
            ui.markdown('''1. The bundled JSON model is loaded automatically.
2. Select **healthy**, 1500 RPM, load 1, severity 0, noise 0.05.
3. Press **Step** and inspect the signals, features and signed scores.
4. Select **inner**, set severity to 1, then Step again.
5. Change RPM, load or noise one at a time. Use Run for repeated windows; Pause to stop.
6. Reset to restore the starting conditions and seed.

**Assessment:** compare the feature changes and predicted class. A virtual fault setting is not proof of diagnostic accuracy. Synthetic amplitudes are arbitrary units; load, severity and noise are dimensionless.''').classes('article')
        with tile('Interactive Python experiment'):
            with ui.element('div').classes('controls'):
                condition=ui.select(list(CONDITIONS),value='healthy',label='Condition').props('dense outlined')
                rpm=ui.number('RPM',value=1500,min=600,max=3600,step=100).props('dense outlined')
                load=ui.number('Load',value=1,min=.1,max=2,step=.1).props('dense outlined')
                severity=ui.number('Severity',value=0,min=0,max=1,step=.1).props('dense outlined')
                noise=ui.number('Noise',value=.05,min=0,max=1,step=.05).props('dense outlined')
            with ui.row().classes('items-center gap-2'):
                ui.button('Step',on_click=lambda:step()).props('dense unelevated');ui.button('Run',on_click=lambda:timer.activate()).props('dense unelevated color=positive');ui.button('Pause',on_click=lambda:timer.deactivate()).props('dense flat');ui.button('Reset',on_click=lambda:reset()).props('dense flat')
            def chart(title,xname,color):
                return ui.echart(dict(animation=False,title=dict(text=title,textStyle=dict(fontSize=13)),grid=dict(left=48,right=12,top=30,bottom=32),xAxis=dict(type='value',name=xname,nameLocation='middle',nameGap=20,axisLabel=dict(fontSize=11)),yAxis=dict(type='value',axisLabel=dict(fontSize=11)),series=[dict(type='line',showSymbol=False,data=[],lineStyle=dict(color=color,width=1))])).classes('compactchart')
            with ui.element('div').classes('plotgrid'):
                plots=[chart('Vibration · time','s','#286ca8'),chart('Motor current · time','s','#19866b'),chart('Vibration spectrum','Hz','#286ca8'),chart('Current spectrum','Hz','#19866b')]
            result=ui.label('Awaiting inference').classes('text-base font-bold')
            table=ui.html('').classes('w-full'); frame=0
            def step():
                nonlocal frame
                try:
                    a,v,q,s,p=evaluate(model,condition=condition.value,rpm=rpm.value,load=load.value,severity=severity.value,noise=noise.value,seed=42+frame);frame+=1
                    for plot,x,y,stride in zip(plots,[a.time,a.time,a.frequency_hz,a.frequency_hz],[a.vibration,a.current,a.vibration_amplitude,a.current_amplitude],[8,8,1,1]):
                        plot.options['series'][0]['data']=[[float(i),float(j)] for i,j in zip(x[::stride],y[::stride])];plot.update()
                    result.set_text(f'Window {frame} · {"Damaged" if p else "Healthy"} · signed scores [{int(s[0])}, {int(s[1])}] · margin {int(s[1])-int(s[0])}')
                    from html import escape
                    table.set_content('<table class="featuretable"><thead><tr><th>Feature</th><th>Floating point</th><th>INT8</th></tr></thead><tbody>'+''.join(f'<tr><td>{escape(n)}</td><td>{x:.6g}</td><td>{int(z)}</td></tr>' for n,x,z in zip(model['feature_names'],v,q))+'</tbody></table>')
                except Exception as e:timer.deactivate();ui.notify(str(e),type='negative')
            def reset():
                nonlocal frame
                timer.deactivate();frame=0
                for control,value in zip([condition,rpm,load,severity,noise],['healthy',1500,1,0,.05]):control.set_value(value)
                step()
            timer=ui.timer(.5,step,active=False);step()
    return timer

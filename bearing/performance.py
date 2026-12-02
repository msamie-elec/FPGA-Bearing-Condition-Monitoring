"""Read-only experiment-scoped analysis; no board access."""
from collections import Counter
from copy import deepcopy
from uuid import uuid4
from datetime import datetime, timezone
import csv, io, json, statistics, zipfile, hashlib
from pathlib import Path
SESSIONS={}
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()
def new_session():
    token=uuid4().hex; SESSIONS[token]={'experiments':{},'active':None,'key':None}; return token
def boundary(token): SESSIONS[token].update(active=None,key=None)
def publish(token,row,metadata):
    s=SESSIONS[token]; rec=metadata.get('recording') or {}; key=tuple(metadata.get(k) for k in ('mode','model_hash','execution','firmware','port'))+(rec.get('sha256') if metadata.get('mode')=='Recorded' else None,)
    if s['active'] is None or key!=s['key']:
        eid=f'EXP-{len(s["experiments"])+1:03d}';s['active']=eid;s['key']=key;s['experiments'][eid]={'created':now(),'rows':[]}
    s['experiments'][s['active']]['rows'].append(dict(deepcopy(row),metadata=deepcopy(metadata),timestamp=now()))
def ratio(a,b): return a/b if b else None
def summarize(rows):
    compared=[r for r in rows if r.get('fpga') is not None]; errors=[abs(int(a)-int(b)) for r in compared for a,b in zip(r['reference'],r['fpga'])]; mismatches=sum(r['reference']!=r['fpga'] for r in compared)
    def decision(v): return 2 if v[0]==v[1] else int(v[1]>v[0])
    matrix=[[0,0,0],[0,0,0]]; fpga_matrix=[[0,0,0],[0,0,0]]; margins=Counter(); cycles=[]; lat=[]; quant=[]; clip=[]; out=[]; timings={k:[] for k in ('python_ms','hardware_transaction_ms','end_to_end_ms')}; acts=Counter()
    for r in rows:
        m=r.get('metadata',{}); margins[abs(r['reference'][1]-r['reference'][0])]+=1
        truth=(m.get('recording') or {}).get('ground_truth') if m.get('mode')=='Recorded' else None
        if truth in (0,1):
            matrix[truth][decision(r['reference'])]+=1
            if r.get('fpga') is not None: fpga_matrix[truth][decision(r['fpga'])]+=1
        if r.get('fpga') is not None and r.get('cycles') is not None:
            cycles.append(r['cycles']); hz=m.get('clock_hz');
            if hz: lat.append(r['cycles']*1e9/hz)
        if 'quantization_error' in m: quant.append(m['quantization_error']);clip.append((m['input_clipped'],len(m['int8_inputs'])));out.append((m['output_clipped'],len(r['reference'])))
        for k in timings:
            if m.get(k) is not None: timings[k].append(m[k])
        for layer in m.get('activations',[]): acts.update(layer)
    tn,fp,th=matrix[0];fn,tp,td=matrix[1]; n=sum(map(sum,matrix)); p=ratio(tp,tp+fp); recall=ratio(tp,tp+fn+td); spec=ratio(tn,tn+fp+th)
    mean=lambda x:statistics.mean(x) if x else None
    return dict(total=len(rows),compared=len(compared),mismatches=mismatches,agreement=ratio(len(compared)-mismatches,len(compared)),class_agreement=ratio(sum(decision(r['reference'])==decision(r['fpga']) for r in compared),len(compared)),mae=mean(errors),max_error=max(errors,default=None),matrix=matrix,fpga_matrix=fpga_matrix,labeled=n,correct=tp+tn,accuracy=ratio(tp+tn,n),decided_accuracy=ratio(tp+tn,n-th-td),ambiguity=ratio(th+td,n),precision=p,recall=recall,specificity=spec,f1=ratio(2*tp,2*tp+fp+fn+td),balanced=(recall+spec)/2 if recall is not None and spec is not None else None,margins=dict(sorted(margins.items())),cycles_mean=mean(cycles),cycles_min=min(cycles,default=None),cycles_max=max(cycles,default=None),latency=mean(lat),jitter=statistics.pstdev(lat) if lat else None,rate=1e9/mean(lat) if lat and mean(lat)>0 else None,input_clip=ratio(sum(a for a,b in clip),sum(b for a,b in clip)),output_clip=ratio(sum(a for a,b in out),sum(b for a,b in out)),quant_mae=[mean([abs(q[i]) for q in quant]) for i in range(len(quant[0]))] if quant else None,activations=dict(sorted(acts.items())),**{k:mean(v) for k,v in timings.items()})
def import_zip(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in ('README.json','sim_imp_score_history.csv'):
            if z.getinfo(name).file_size>20_000_000: raise ValueError('Export too large')
        meta=json.loads(z.read('README.json')); rows=[]
        # Legacy metadata describes final state, not necessarily every row. Never infer truth.
        for r in csv.DictReader(io.StringIO(z.read('sim_imp_score_history.csv').decode('utf-8-sig'))):
            rows.append(dict(reference=[int(r['python_score_healthy']),int(r['python_score_damaged'])],fpga=[int(r['fpga_score_healthy']),int(r['fpga_score_damaged'])] if r['fpga_score_healthy'] else None,cycles=int(r['fpga_cycles']) if r['fpga_cycles'] else None,metadata={'legacy_context':meta}))
        return rows
METRICS=[('total','Inferences','N = number of completed rows'),('compared','Hardware comparisons','N_c = rows with FPGA output'),('mismatches','Mismatches','Count vectors with any unequal output'),('agreement','Exact agreement','(N_c − mismatches) / N_c'),('class_agreement','Decision agreement','Equal argmax decisions, including ties / N_c'),('mae','Output MAE','Sum absolute integer score differences / compared output count'),('max_error','Maximum error','Maximum absolute integer score difference'),('accuracy','Correct unambiguous / all','(TP + TN) / all labelled windows'),('decided_accuracy','Decided accuracy','(TP + TN) / non-tied labelled windows'),('ambiguity','Tie rate','(healthy ties + damaged ties) / labelled windows'),('precision','Precision','TP / (TP + FP)'),('recall','Sensitivity','TP / (TP + FN + damaged ties)'),('specificity','Specificity','TN / (TN + FP + healthy ties)'),('f1','F1','2TP / (2TP + FP + FN + damaged ties)'),('balanced','Balanced accuracy','(Sensitivity + specificity) / 2'),('cycles_mean','Mean cycles','Arithmetic mean of reported FPGA cycles'),('cycles_min','Minimum cycles','Minimum reported cycles'),('cycles_max','Maximum cycles','Maximum reported cycles'),('latency','Core latency (ns)','Mean of cycles × 10^9 / configured clock Hz'),('jitter','Core jitter (ns)','Population standard deviation of core latency'),('rate','Ideal sequential rate (/s)','10^9 / mean core latency in ns; excludes overhead'),('python_ms','Python inference (ms)','Mean host reference prediction duration, includes encoding'),('hardware_transaction_ms','Hardware transaction (ms)','Mean wall time around board readiness check and compare; includes UART, host and scheduling'),('end_to_end_ms','Processing time (ms)','Mean step start to inference completion; excludes GUI rendering and acquisition'),('input_clip','Input clipping','Rounded preclip values outside INT8 / input count'),('output_clip','Output clipping (host trace)','Shifted final layer values outside INT8 / output count')]
PERCENT={'agreement','class_agreement','accuracy','decided_accuracy','ambiguity','precision','recall','specificity','f1','balanced','input_clip','output_clip'}
DEFINITIONS = [
('Completed inference records','Establishes the amount of evidence collected.'),
('Inference records containing an FPGA result','Shows how many software results were actually checked against hardware.'),
('Compared vectors with at least one different integer score','Detects arithmetic disagreement even when the class is unchanged.'),
('Fraction of compared vectors identical in every output','Measures bit-exact output equivalence, not diagnostic accuracy.'),
('Fraction with the same predicted class or tie','Measures decision consistency; unequal scores can still agree.'),
('Mean absolute difference between paired integer outputs','Measures typical numerical disagreement in score units.'),
('Largest absolute difference between paired outputs','Identifies worst observed numerical disagreement.'),
('Fraction of labelled windows correctly classified without a tie','Counts ambiguous outcomes as unsuccessful.'),
('Accuracy among labelled windows with a definite decision','Must be interpreted alongside tie rate; excludes abstentions.'),
('Fraction of labelled windows with equal class scores','Measures inability to choose between classes.'),
('Fraction of damaged predictions that are truly damaged','Measures reliability of positive predictions; excludes ties.'),
('Fraction of damaged windows correctly identified','Damaged ties count as missed detections.'),
('Fraction of healthy windows correctly identified','Healthy ties count as unsuccessful decisions.'),
('Harmonic mean of precision and tie-penalised sensitivity','Summarises positive-class performance under this tie policy.'),
('Mean of sensitivity and specificity','Balances the two classes; requires both classes.'),
('Average reported FPGA clock cycles per inference','Measures computational work independent of clock frequency.'),
('Smallest observed FPGA cycle count','Best observed core execution count.'),
('Largest observed FPGA cycle count','Worst observed core execution count.'),
('Mean elapsed core computation time derived from cycles','Excludes communication and host overhead.'),
('Population standard deviation of derived core times','Measures variability of core execution, not UART jitter.'),
('Reciprocal of mean core latency','Ideal serial core rate, not measured system throughput.'),
('Mean host reference prediction time including encoding','Measures software-side computation.'),
('Mean wall time of readiness check and FPGA comparison','Includes communication and host scheduling overhead.'),
('Mean elapsed processing time from step start to inference completion','Excludes GUI rendering and acquisition.'),
('Fraction of rounded input values outside signed INT8 range','Indicates information loss due to input saturation.'),
('Fraction of shifted final-layer values outside signed INT8 range','Host-derived saturation evidence, not FPGA internal measurement.')]

def configuration_summary(k,e,import_name=None):
    rows=e['rows']; m=rows[-1].get('metadata',{}) if rows else {}; legacy=m.get('legacy_context') or {}; rec=m.get('recording') or {}; fields=dict(m.get('recording_fields') or [])
    source=(f'Results loaded from uploaded ZIP: {import_name}. Independent of the current main workspace.' if import_name else 'Results received directly from the main workspace. Refer to the main workspace for the experimental setup and execution controls.')
    def val(x): return 'Not available' if x is None else str(x)
    items={'Experiment':k,'Created / imported (UTC)':e.get('created'),'Input mode':m.get('mode'),'Execution':m.get('execution'),'Recording':rec.get('source_file'),'Bearing':rec.get('bearing_id'),'Known condition':fields.get('Known condition'),'Speed':fields.get('Rotational speed'),'Load torque':fields.get('Load torque'),'Radial force':fields.get('Radial force'),'Model':m.get('model_name'),'Topology':' → '.join(map(str,m.get('topology') or [])) or None,'Model quality':m.get('model_status'),'FPGA firmware':m.get('firmware'),'FPGA model acknowledged':m.get('model_acknowledged'),'Serial port':m.get('port'),'Completed inferences':len(rows)}
    if legacy: items['Historical context']='Legacy export: per-inference configuration not verified'
    return source,[(a,val(b)) for a,b in items.items() if b is not None]

def register_page(ui):
    @ui.page('/performance/{token}')
    def page(token: str):
        if token not in SESSIONS:
            ui.label('Session unavailable. Open from main workspace.'); return
        session=SESSIONS[token]; imported={}
        ui.add_head_html("""<style>
        body {background:#f5f7fa;color:#243247} .pv-card {border:1px solid #dce2ea;border-radius:12px;box-shadow:none!important;padding:22px!important} .pv-nav {min-height:65px;text-transform:none!important} .pv-grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px;width:100%} .pv-metric {border:1px solid #e0e5ed;border-radius:9px;padding:15px;min-width:0} .pv-value {font-size:25px;font-weight:650;color:#243247} .pv-muted {color:#64748b;font-size:13px} .pv-equation {font-family:Georgia,serif;font-size:20px;text-align:center;padding:18px;background:#f7f9fc;border-radius:8px;width:100%;overflow-wrap:anywhere} .pv-matrix {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;width:100%;max-width:650px;align-items:center;text-align:center} .pv-cell {padding:20px 5px;border-radius:7px;font-size:24px;font-weight:700} @media(max-width:650px){.pv-card{padding:12px!important}.pv-cell{font-size:18px;padding:12px 2px}}
         .pv-config-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;width:100%;min-width:0} @media(max-width:850px){.pv-config-grid{grid-template-columns:repeat(2,minmax(0,1fr))}} @media(max-width:480px){.pv-config-grid{grid-template-columns:minmax(0,1fr)}} .pv-config-item {min-width:0;width:100%;align-items:stretch} .pv-config-item .q-label,.pv-config-item .nicegui-label,.pv-config-value,.pv-muted,.pv-value {max-width:100%;min-width:0;white-space:normal;overflow-wrap:anywhere;word-break:normal} .pv-grid {grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr))} .pv-nav .q-btn__content {white-space:normal;overflow-wrap:anywhere}
        </style>""")
        def card(): return ui.card().classes('pv-card w-full')
        def heading(t): return ui.label(t).classes('text-lg font-bold text-slate-800')
        def muted(t): return ui.label(t).classes('pv-muted')
        def selected():
            k=session['active'] if selection.value=='Live' else selection.value
            return k,session['experiments'].get(k,imported.get(k,{'rows':[]}))
        def config_data():
            k,e=selected();return {'experiment_id':k,'created':e.get('created'),'import_name':e.get('import_name'),'per_inference_configuration':[{'timestamp':r.get('timestamp'),'metadata':r.get('metadata',{})} for r in e['rows']]}
        def download_config(): ui.download(json.dumps(config_data(),indent=2,default=str).encode(),'experiment_configuration.json')
        def show_config():
            with ui.dialog() as dialog, card().classes('max-w-5xl'):
                heading('Full experiment configuration');ui.label(json.dumps(config_data(),indent=2,default=str)).style('white-space:pre-wrap;overflow-wrap:anywhere;max-height:65vh;overflow:auto').classes('w-full font-mono text-sm');ui.button('Close',on_click=dialog.close)
            dialog.open()
        def export():
            k,e=selected();ui.download(json.dumps({'experiment_id':k,**e,'metrics':summarize(e['rows']),'methodology':METRICS},indent=2).encode(),'performance.json')
        def options():
            opts={'Live':'Follow latest experiment'}
            for k,e in session['experiments'].items():
                m=e['rows'][0]['metadata'];opts[k]=f'{k} · {m.get("mode")} · {(m.get("recording") or {}).get("source_file",m.get("execution"))}'
            opts.update({k:k for k in imported})
            if selection.options!=opts: selection.set_options(opts,value=selection.value)
        async def upload(e):
            try:
                f=getattr(e,'file',None);name=f.name if f else e.name;key='Imported '+uuid4().hex[:8]+' '+name
                imported[key]={'created':now(),'rows':import_zip(await f.read() if f else e.content.read()),'import_name':name};options();selection.set_value(key)
            except Exception as ex: ui.notify(str(ex),type='negative')
        labels={}
        def metrics(start,end):
            with ui.element('div').classes('pv-grid'):
                for k,t,d in METRICS[start:end]:
                    with ui.column().classes('pv-metric gap-1'):
                        muted(t).tooltip(d);labels[k]=ui.label('N/A').classes('pv-value')
        def chart(title,kind='bar'):
            return ui.echart({'title':{'text':title,'left':'center','textStyle':{'fontSize':15}},'grid':{'top':60,'bottom':65,'left':65,'right':25},'animation':False,'tooltip':{'trigger':'axis'},'xAxis':{'type':'category','data':[]},'yAxis':{'type':'value'},'series':[{'type':kind,'data':[],'itemStyle':{'color':'#7895c5'}}]}).classes('w-full h-80')
        names=['Experiment manager','SIM / IMP verification','Diagnostic performance','Latency & throughput','Quantisation analysis','FPGA implementation','Batch experiments','Engineering report','Metric reference guide']
        icons=['folder_open','compare_arrows','bar_chart','timer','tune','memory','science','description','menu_book']
        with ui.column().classes('w-full max-w-6xl mx-auto gap-4'):
            with ui.column().classes('w-full bg-slate-800 text-white rounded-lg p-5 gap-1'):
                ui.label('PERFORMANCE & VALIDATION').classes('text-xl font-bold');ui.label('FPGA Neural Accelerator · Bearing condition monitoring').classes('text-sm text-slate-200')
            muted('Read-only analysis · FPGA remains controlled by the main workspace')
            selection=ui.select({'Live':'Follow latest experiment'},value='Live',label='Experiment source').classes('w-full')
            with ui.tabs().classes('hidden') as tabs:
                ts=[ui.tab(n) for n in names]
            with ui.element('div').classes('grid grid-cols-2 md:grid-cols-3 gap-2 w-full'):
                for t,n,ic in zip(ts,names,icons):
                    ui.button(n,icon=ic,on_click=lambda t=t:tabs.set_value(t)).props('outline no-caps').classes('pv-nav w-full text-slate-600')
            with ui.tab_panels(tabs,value=ts[0],keep_alive=True).classes('w-full bg-transparent').props('animated=false'):
                with ui.tab_panel(ts[0]).classes('p-0 gap-4'):
                    with card():
                        heading('01 · Experiment configuration');source_label=ui.label('').classes('font-medium');source_note=muted('');summary=ui.column().classes('w-full gap-4');ui.button('View full experiment configuration',icon='description',on_click=show_config).props('outline no-caps').classes('w-full');ui.button('Export full configuration (JSON)',icon='download',on_click=download_config).props('flat no-caps')
                    with card():
                        heading('Historical experiments');muted('Import a previously exported ZIP. Legacy files may lack per-inference metadata.');ui.upload(label='Import exported results ZIP',on_upload=upload,auto_upload=True).props('accept=.zip').classes('w-full')
                with ui.tab_panel(ts[1]).classes('p-0 gap-4'):
                    with card(): heading('02 · Hardware verification');metrics(0,7);muted('Exact agreement measures arithmetic equivalence, not diagnostic accuracy.');history=chart('Python and FPGA output scores','line');history.options['legend']={'bottom':0}
                with ui.tab_panel(ts[2]).classes('p-0 gap-4'):
                    with card(): heading('03 · Diagnostic validation');metrics(7,15);matrix=ui.column().classes('w-full gap-4');margin=chart('Signed classification margin by known condition')
                with ui.tab_panel(ts[3]).classes('p-0 gap-4'):
                    with card(): heading('04 · Computational performance');metrics(15,24);muted('Core latency excludes UART and host processing. Ideal sequential rate is not measured throughput.');latplot=chart('Reported FPGA cycles per inference','line')
                    with card():
                        heading('Archived Experiment 6 · topology comparison')
                        muted('Separate historical hardware runs; not measurements from the selected live experiment. Baseline A export unavailable.')
                        evidence_path=Path(__file__).resolve().parent.parent/'docs/evidence/experiment6/summary.json'
                        if evidence_path.is_file():
                            evidence=json.loads(evidence_path.read_text())
                            ui.table(columns=[{'name':k,'label':t,'field':k,'align':'left'} for k,t in [('test','Test'),('topology','Topology'),('comparisons','Compared'),('matches','Exact matches'),('cycles','Cycles'),('latency_ns','Core ns')]],rows=evidence,row_key='test').classes('w-full')
                            ui.echart({'tooltip':{'trigger':'axis'},'grid':{'left':65,'right':20,'bottom':45},'xAxis':{'type':'category','data':[r['test']+' · '+r['topology'] for r in evidence]},'yAxis':{'type':'value','name':'Cycles'},'series':[{'type':'bar','data':[r['cycles'] for r in evidence]}]}).classes('w-full h-64')
                        else: muted('Archived evidence not installed.')
                with ui.tab_panel(ts[4]).classes('p-0 gap-4'):
                    with card(): heading('05 · Quantisation');metrics(24,26);quant=ui.column().classes('w-full');activation=chart('Host activation counts');feature=ui.select({},label='Feature to inspect').classes('w-full');featureplot=chart('Feature values across inferences','line');muted('Feature history is observational; host activation values are not FPGA readback.')
                with ui.tab_panel(ts[5]).classes('p-0'):
                    from .implementation_dashboard import render
                    render(ui)
                with ui.tab_panel(ts[6]).classes('p-0'):
                    with card(): heading('Batch experiments');muted('Automated multi-recording execution requires a separate execution controller and exclusive FPGA ownership. Not implemented in this read-only release.')
                with ui.tab_panel(ts[7]).classes('p-0'):
                    with card(): heading('Engineering report');muted('Export the selected experiment, per-inference evidence and computed metrics as JSON.');ui.button('Export experiment and analysis JSON',icon='download',on_click=export).props('no-caps')
                with ui.tab_panel(ts[8]).classes('p-0 gap-4'):
                    for title,a,b in [('Hardware verification',0,7),('Diagnostic validation',7,15),('Computational performance',15,24),('Quantisation',24,26)]:
                        with card():
                            heading(title)
                            for (k,t,d),(definition,meaning) in zip(METRICS[a:b],DEFINITIONS[a:b]):
                                ui.label(t).classes('font-bold text-base');muted('Definition');ui.label(definition);muted('Equation / calculation');ui.label(d+(' × 100%' if k in PERCENT else '')).classes('pv-equation');
                                if k=='latency':muted('Worked example');ui.label('68 cycles ÷ 100 MHz = 680 ns').classes('pv-equation')
                                muted('Engineering interpretation');ui.label(meaning);ui.separator()
                    with card():
                        heading('Methodology and limitations');ui.label('TP/TN: correct damaged/healthy predictions. FP/FN: opposite non-tied predictions. Ties are unsuccessful for overall accuracy, sensitivity and specificity. Precision excludes ties. Undefined denominators are N/A. Only recorded ground truth is scored; windows are not independent bearings.');ui.label('Input encoding: q = clip(rint((x − center)/scale × INPUT_GAIN), −128, 127). Reconstruction: q × scale / INPUT_GAIN + center. Per-feature MAE uses original units. Clock frequency is nominal. Legacy exports lack reliable per-row context.')
        last=[None]
        def refresh():
            options();k,e=selected();rows=e['rows'];m=rows[-1].get('metadata',{}) if rows else {};s=summarize(rows)
            signature=(k,len(rows),feature.value)
            if last[0]==signature:return
            last[0]=signature
            source,items=configuration_summary(k,e,e.get('import_name'));d=dict(items);fields=dict(m.get('recording_fields') or [])
            source_label.set_text('Results loaded from an exported experiment' if e.get('import_name') else 'Results received from the main workspace');source_note.set_text(source)
            summary.clear()
            with summary:
                for title,keys in [('Experiment summary',['Experiment','Input mode','Execution','Bearing','Known condition','Recording','Completed inferences']),('Operating conditions',['Speed','Load torque','Radial force']),('Neural network and implementation',['Topology','Model','Model quality','FPGA firmware','FPGA model acknowledged','Serial port','Historical context'])]:
                    vals=[(x,d[x]) for x in keys if x in d]
                    if title=='Experiment summary' and fields.get('Damage location'):vals.append(('Damage location',fields['Damage location']))
                    if not vals:continue
                    ui.separator();ui.label(title).classes('font-bold')
                    with ui.element('div').classes('pv-config-grid'):
                        for a,b in vals:
                            display = 'Experimental — not accepted' if a == 'Model quality' and b == 'experimental_quality_not_accepted' else b
                            if a == 'FPGA model acknowledged': display = {'True':'Yes','False':'No'}.get(b,b)
                            if a == 'Model' and d.get('Topology'): display = f'{b} · {d["Topology"]}'
                            with ui.column().classes('pv-config-item gap-1'):
                                muted(a)
                                ui.label(display).classes('pv-config-value font-medium').style('width:100%;min-width:0;white-space:normal;overflow-wrap:anywhere').tooltip(b)
            for key,label in labels.items():
                v=s[key];label.set_text('N/A' if v is None or (key=='mismatches' and not s['compared']) else f'{100*v:.2f}%' if key in PERCENT else f'{v:.5g}')
            matrix.clear()
            with matrix:
                for title,mat in [('Python reference',s['matrix']),('FPGA',s['fpga_matrix'])]:
                    ui.label(title+' · Classification matrix').classes('font-bold')
                    if not sum(map(sum,mat)):muted('No labelled results available.');continue
                    with ui.element('div').classes('pv-matrix'):
                        for x in ['Actual / predicted','Healthy','Damaged','Ambiguous']:muted(x)
                        for i,row in enumerate(mat):
                            ui.label(('Healthy','Damaged')[i]);
                            for j,v in enumerate(row):ui.label(str(v)).classes('pv-cell').style('background:'+('#dceee3' if i==j and v else '#f4e6ca' if j==2 and v else '#f7dcdc' if v else '#f0f2f5'))
                    n=sum(map(sum,mat));correct=mat[0][0]+mat[1][1];ties=mat[0][2]+mat[1][2];ui.label(f'{correct} correct · {ties} ambiguous · {n-correct-ties} incorrect out of {n} labelled windows.');muted('Window-level results; not independent bearing validation.')
            counts={0:Counter(),1:Counter(),None:Counter()}
            for r in rows:
                md=r.get('metadata',{});truth=(md.get('recording') or {}).get('ground_truth') if md.get('mode')=='Recorded' else None;counts[truth if truth in (0,1) else None][r['reference'][1]-r['reference'][0]]+=1
            bins=sorted(set().union(*(c.keys() for c in counts.values())));margin.options['xAxis']['data']=bins; margin.options['legend']={'bottom':0};margin.options['series']=[{'name':name,'type':'bar','data':[counts[t][x] for x in bins],'itemStyle':{'color':color}} for t,name,color in [(0,'Healthy bearing','#7895c5'),(1,'Damaged bearing','#78ab89'),(None,'Unknown truth','#a0a5ad')] if counts[t]];margin.update()
            x=list(range(1,len(rows)+1));history.options['xAxis']['data']=x;history.options['series']=[{'name':f'{key} {name}','type':'line','data':[r[key][j] if r.get(key) is not None else None for r in rows],'lineStyle':{'type':'dashed' if key=='fpga' else 'solid'}} for key in ('reference','fpga') for j,name in enumerate(('healthy','damaged')) if any(r.get(key) is not None for r in rows)];history.update()
            latplot.options['xAxis']['data']=x;latplot.options['series'][0]['data']=[r.get('cycles') if r.get('fpga') is not None else None for r in rows];latplot.update()
            activation.options['xAxis']['data']=list(map(str,s['activations']));activation.options['series'][0]['data']=list(s['activations'].values());activation.update()
            ns=m.get('feature_names',[]);opts={i:n for i,n in enumerate(ns)}
            if feature.options!=opts:feature.set_options(opts,value=0 if opts else None)
            i=feature.value;featureplot.options['xAxis']['data']=x;featureplot.options['series'][0]['data']=[r['metadata'].get('features',[])[i] if i is not None and len(r['metadata'].get('features',[]))>i else None for r in rows];featureplot.update()
            quant.clear()
            with quant:
                ui.label('Per-feature reconstruction MAE').classes('font-bold')
                if s['quant_mae']:
                    ui.table(columns=[{'name':'feature','label':'Feature','field':'feature'},{'name':'mae','label':'MAE (original units)','field':'mae'}],rows=[{'feature':n,'mae':f'{v:.6g}'} for n,v in zip(ns,s['quant_mae'])]).classes('w-full')
                if not s['quant_mae']:muted('Not available')
        ui.timer(1,refresh);refresh()

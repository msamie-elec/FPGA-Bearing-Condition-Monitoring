"""Archived routed implementation evidence; independent of experiment execution."""
from pathlib import Path
import hashlib, json
ROOT=Path(__file__).with_name('implementation_evidence')
RESOURCES=[('LUTs',2635,20800),('Flip-flops',1604,41600),('DSP48E1',8,90),('BRAM18 equivalents',8,100)]
REPORTS={'utilization':'Resource utilisation','timing_summary':'Timing summary','power':'Power analysis','drc':'Design rule checks','methodology':'Methodology','route_status':'Routing status','cdc':'Clock domain crossing','critical_paths':'Critical paths','clock_utilization':'Clock utilisation','io':'I/O','timing_exceptions':'Timing exceptions'}
def evidence_manifest():
    return {'source':'engineering_reports(2).zip','report_date':'2026-12-01 16:02 (report local time)','device':'xc7a35ticsg324-1L','design':'bearing_top','tool':'Vivado 2025.2.1','bitstream_sha256':None,'reports':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob('*.rpt'))}}
def render(ui):
    def card(): return ui.card().classes('pv-card w-full')
    def heading(t): return ui.label(t).classes('text-lg font-bold text-slate-800')
    def note(t): return ui.label(t).classes('pv-muted')
    def metric(t,v):
        with ui.column().classes('pv-metric gap-1'):
            note(t);ui.label(v).classes('pv-value')
    def table(cols,rows):
        keys=[str(i) for i in range(len(cols))]
        ui.table(columns=[{'name':k,'label':c,'field':k,'align':'left'} for k,c in zip(keys,cols)],rows=[dict(zip(keys,r)) for r in rows],row_key='0').classes('w-full').props('flat bordered hide-bottom')
    with card():
        with ui.row().classes('items-center gap-4'):
            ui.icon('memory',size='42px').classes('text-blue-grey-6')
            with ui.column().classes('gap-1'):
                heading('FPGA implementation · Arty A7-35T');note('Artix-7 · XC7A35TICSG324-1L · Vivado 2025.2.1')
        note('All FPGA metrics are reference-board guidance for the Digilent Arty A7-35T. Other targets require compatible firmware, adapted constraints and independent CAD and hardware verification.')
        note('Archived routed baseline · 1 December 2026, 16:02 · bearing_top. Independent of selected experiment. Exact programmed bitstream identity has not been verified against these reports.')
        with ui.element('div').classes('pv-grid'):
            for t,v in [('Clock frequency','100 MHz'),('Setup slack','+1.112 ns'),('On-chip power estimate','82 mW'),('DRC violations','0')]: metric(t,v)
    with card():
        heading('Device resource utilisation')
        for name,used,total in RESOURCES:
            pct=100*used/total
            with ui.row().classes('w-full items-center justify-between'):
                ui.label(name).classes('font-medium');note(f'{used:,} / {total:,} · {pct:.1f}%')
            ui.linear_progress(value=pct/100,show_value=False).props('rounded size=10px color=blue-grey-5').classes('w-full')
        note('Source: hierarchical utilisation report. Total LUTs include 268 LUTRAMs.')
        heading('Hierarchical utilisation')
        table(['Module','LUTs','FFs','DSP','BRAM18'],[['Neural IP',1049,527,8,8],['AXI wrapper only',1107,660,0,0],['UART bridge',339,285,0,0],['UART PHY',139,103,0,0],['Top-level only',2,29,0,0],['Complete design',2635,1604,8,8]])
        note('Cross-hierarchy LUT combining can cause differences in sums.')
    with card():
        heading('Timing closure and routing')
        table(['Metric','Routed result'],[['Clock period','10 ns'],['Worst setup slack','+1.112 ns'],['Worst hold slack','+0.031 ns'],['Total negative / hold slack','0 / 0 ns'],['Setup / hold failing endpoints','0 / 0'],['Pulse-width slack','+3.750 ns'],['Fully routed nets','3,711 / 3,711'],['Routing errors','0']])
        note('All user-specified timing constraints met. This is not a measured maximum clock frequency or complete external interface sign-off.')
    with card():
        heading('Estimated on-chip power')
        ui.echart({'tooltip':{'trigger':'item'},'legend':{'bottom':0},'series':[{'type':'pie','radius':['48%','72%'],'label':{'formatter':'{b}: {c} mW'},'data':[{'name':'Static','value':62,'itemStyle':{'color':'#7894bd'}},{'name':'Dynamic','value':20,'itemStyle':{'color':'#91b4a2'}}]}]}).classes('w-full h-64')
        note('82 mW total · medium confidence · no simulation activity file. Actual dynamic power depends on switching activity; not measured board power.')
    with card():
        heading('Implementation checks and limitations')
        table(['Check','Result'],[['DRC','0 violations'],['TIMING-18','4 warnings: LED[0:2] and TX missing output delays'],['RTGT-1','1 RAM retargeting advisory'],['CDC','Archived report available; not independent CDC sign-off']])
    with card():
        heading('Runtime-configurable architecture')
        ui.html('''<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;text-align:center"><div style="background:#e6edf7;padding:12px;border-radius:8px">Model A<br>8 → 4 → 2</div><div style="background:#e6edf7;padding:12px;border-radius:8px">Model B<br>16 → 8 → 2</div><div style="background:#e6edf7;padding:12px;border-radius:8px">Model C<br>24 → 16 → 2</div></div><div style="text-align:center;padding:10px">↓</div><div style="background:#edf0f5;padding:14px;text-align:center;border-radius:8px">Runtime programming · topology, weights, biases</div><div style="text-align:center;padding:10px">↓</div><div style="background:#222e40;color:white;padding:20px;border-radius:8px;text-align:center"><b>SAME FPGA BITSTREAM</b><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px"><div>Configuration registers</div><div>Weight memory</div><div>Eight DSP multipliers</div><div>Control and interfaces</div></div></div>''') .classes('w-full')
        note('Illustrative supported topologies. Resources and timing constraints stay fixed for the same bitstream; inference cycles and actual dynamic power may vary. See Latency & throughput for selected experiment measurements.')
    with card():
        heading('Original Vivado report library')
        for stem,label in REPORTS.items():
            p=ROOT/(stem+'.rpt')
            if p.is_file(): ui.button(label,icon='download',on_click=lambda p=p:ui.download(p.read_bytes(),p.name)).props('outline no-caps').classes('w-full')
            else: note(label+' — unavailable')
        ui.button('Download evidence manifest (JSON)',icon='download',on_click=lambda:ui.download(json.dumps(evidence_manifest(),indent=2).encode(),'implementation_manifest.json')).props('flat no-caps')

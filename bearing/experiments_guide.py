"""Read-only instructions for the existing Main workspace."""
from html import escape
from nicegui import ui
EXPERIMENTS=[
('Virtual bearing monitoring','Generate controlled feature vectors and observe the reference network response.','Bundled model; no FPGA required.','Virtual → Signals / FFT → Features → SIM',[
'Select Main workspace. In 01 · Input source select Virtual. In 04 · Execution select Python only. Click Reset to clear history.',
'Set Condition to healthy, RPM to 1500, Load to 1, Severity to 0 and Noise to 0.05. Click Step.',
'Open Signals / FFT and examine vibration and motor-current waveforms and spectra. Open Features to inspect floating-point features and signed INT8 values.',
'Return to Neural network and record SIM scores. Select outer condition and set Severity to 0.5. Click Step again.',
'Change RPM, Load or Noise one at a time. Click Run to collect several windows, then Pause. Inspect the score history.'], 'Signals, features and scores may change with operating conditions. SIM is the integer Python reference; IMP remains empty. Virtual windows use changing seeds, so this is not a strictly paired sensitivity test.','Demonstrates the software-to-IP input pipeline. A predicted class change is not guaranteed or evidence of diagnostic accuracy.'),
('Physical FPGA verification','Verify that physical hardware returns exactly the same signed scores as the Python reference.','Arty A7 with compatible FBCM_20 firmware programmed via Vivado Hardware Manager; USB cable and correct Windows COM port.','USB / UART → Program model → Step → SIM / IMP',[
'Connect the Arty A7 and program the compatible bearing_top.bit using Vivado Hardware Manager if needed. Close other serial applications.',
'In Main workspace enter the actual Serial port (for example COM4). Click Connect FPGA and wait for a firmware identifier.',
'Keep the bundled model or use Load model JSON to select a compatible model. Click Program model and wait for Model: acknowledged.',
'Select Virtual and Python + FPGA. Click Reset, then Step. Compare both signed SIM and IMP scores and the reported cycle count.',
'Click Run, allow several windows to complete, then Pause. Check the comparison and mismatch counts. Click Export results if evidence is needed.'], 'Firmware identification and model acknowledgement must succeed. UART recent valid response can become idle after three seconds. Exact match means both signed scores agree, not just the class.','Pass for this test: every intended inference has a completed hardware comparison and every comparison matches. A mismatch or communication error requires investigation; parity is not diagnostic accuracy.'),
('Real experimental data','Replay measured vibration and motor current through the same inference pipeline.','Download K001 (healthy) and KA04 (outer-race damage) recordings from the official dataset; extract locally. Use a compatible model and note its quality status.','MAT recording → Window → Features → Inference',[
'Use Official dataset in Main workspace to access the Paderborn downloads. Extract the archives locally and retain the original MAT filenames.',
'Select Recorded under Input source. Click Open MAT recording and select N09_M07_F10_K001_1.mat (or an available recording of that specimen). Wait for the filename and specimen ID.',
'Select Python only, or complete Experiment 2 before selecting Python + FPGA. Click Reset and set Next window start sample to 0.',
'Click Step. Examine Signals / FFT, Features and Neural network. The next window offset advances by 8192 samples.',
'Click Run for a few windows, then Pause before the recording ends. Export results. Repeat with N09_M07_F10_KA04_1.mat under matching operating conditions.'], 'Recorded signals differ from synthetic signals. The known specimen condition and predicted class can disagree. Stop or reset if the next window exceeds the recording.','Record specimen, operating condition, scores and predicted class. Assess hardware parity separately from classification; two recordings do not establish generalisation.'),
('Manual neural network inputs','Inspect feature encoding and host arithmetic without signal generation.','Compatible model loaded; Python only or a programmed FPGA.','Manual → Features → Step → Inspect',[
'Select Manual in Input source. The Features tab opens automatically. Select Python only initially and click Reset.',
'Enter 0 in each floating-point feature field. Click Step and record the INT8 values and SIM scores.',
'Change one feature value, leaving the others unchanged. Click Step and compare encoded values and scores. Try a larger value to observe clipping if reached.',
'Open Neural network. Set Layer (1-based) to 1, Neuron to 0 and Input to 0. Click Inspect to view the weight, bias and host trace.',
'Repeat with another valid neuron or input index. If Experiment 2 is complete, select Python + FPGA and repeat the same manual vector.'], 'Manual fields are floating-point features, not raw INT8 inputs. The inspector reports Python host trace, not an internal FPGA probe. Signals / FFT is empty in manual mode.','Demonstrates quantisation, configurable weights and deterministic integer arithmetic. For identical inputs and model, hardware and reference scores should agree.'),
('Export and analyse results','Preserve evidence for independent analysis and engineering review.','At least one completed inference; spreadsheet or Python for external analysis.','Run → Pause → Export results → ZIP',[
'Select a source and model in Main workspace. Click Reset before starting a new controlled run.',
'Click Step or Run to collect windows. Click Pause when enough results are available.',
'Click Export results and save bearing_results.zip. Extract into a clearly named experiment folder.',
'Open sim_imp_score_history.csv and host_feature_history.csv. Compare scores, match flags and cycle counts where hardware was used.',
'For Virtual or Recorded input, inspect host_signal_samples.csv and host_fft.csv. Read README.json for context and provenance. Repeat separately for another model or condition.'], 'Score and feature histories cover completed windows. Signal and FFT files describe the latest available window, not the entire run. Manual mode has no signal files.','Check missing hardware results versus actual mismatches. Core latency is cycles / 100 MHz; it excludes UART and host processing.'),
('Configurable neural accelerator','Demonstrate runtime topology changes without rebuilding the FPGA bitstream.','Compatible JSON models with different supported topologies; FPGA setup from Experiment 2.','Load JSON → Program model → Step → Compare',[
'In Main workspace connect the programmed FPGA as in Experiment 2. Select Python + FPGA.',
'Use Load model JSON to load build/bearing/topology_search/bearing_model.json. Click Program model.',
'Select Manual, set all feature fields to zero and click Step. Record topology, SIM and IMP scores, and cycles. Export results.',
'Use Load model JSON to select another compatible model, for example from docs/evidence/fbcm4_historical/fbcm4_16/ or fbcm4_24/ if accepted by the loader. These are historical models, not qualified diagnostic models.',
'Click Program model again after every model change. Select Manual and set all feature fields to zero. Click Step and record the new topology, parity and cycles. Export separately. Do not reprogram the bitstream between models.'], 'The network drawing and feature fields follow the loaded model. Different models can have different scores and cycle counts. A rejected model must not be forced into hardware.','Pass: at least two accepted, distinct topologies run on the same bitstream with exact score parity. Different feature dimensions mean this is an IP flexibility test, not a fair diagnostic accuracy comparison.')]

# Native guide layout; artwork is independent of the page text.
from .data_modelling import wave, network
import re
CSS = """<style>
.exp-shell{display:grid;grid-template-columns: minmax(230px,24%) minmax(0,1fr);gap:12px;width:100%;align-items:start}
.exp-nav,.exp-detail{background:white;border:1px solid #c7d6e8;border-radius:12px;padding:14px;min-width:0;box-sizing:border-box}
.exp-nav{position:sticky;top:8px}.exp-nav .exp-choice{width:100%;display:grid;grid-template-columns:64px minmax(0,1fr);gap:10px;align-items:center;text-align:left;padding:10px;border:1px solid transparent;border-radius:8px;cursor:pointer;background:white;color:#17354d}.exp-nav .exp-choice:hover,.exp-nav .exp-choice.active{background:#e2ebfa;border-color:#8ba8d4}.exp-choice img{width:64px;height:58px;object-fit:contain}.exp-choice strong{font-size:15px;line-height:1.3;display:block}.exp-choice small{font-size:13px;line-height:1.35;display:block;margin-top:4px}.exp-detail .exp-head{background:#e5edf9;padding:16px;border-radius:9px;margin-bottom:12px}.exp-detail .exp-head p{margin:0}.exp-detail .exp-grid{display:grid;grid-template-columns:minmax(0, .95fr) minmax(0,1.15fr);gap:12px;align-items:start}.exp-detail .exp-card{border:1px solid #c7d6e8;border-radius:9px;padding:14px;min-width:0;overflow-wrap:anywhere}.exp-detail .exp-card h3{background:#eef3fa;margin:-14px -14px 12px;padding:10px 14px;border-radius:9px 9px 0 0}.exp-detail ol{padding-left:28px;margin:0}.exp-detail ol>li{padding:0 0 12px 4px}.exp-detail ol>li::marker{font-weight:700;color:#315e9c}.exp-detail ul{padding-left:20px;margin:5px 0}.exp-detail ul li{padding:3px 0}.exp-detail img{width:100%;height:auto;object-fit:contain;max-height:330px}.exp-detail .exp-bottom{margin-top:12px;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)}.exp-detail .exp-flow{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.exp-detail .exp-flow b{background:#e5edf8;padding:8px;border-radius:6px}.exp-detail .exp-card p:last-child{margin-bottom:0}@media(max-width:1050px){.exp-detail .exp-grid{grid-template-columns:1fr}}@media(max-width:720px){.exp-shell{grid-template-columns:1fr}.exp-nav{position:static}}
</style>"""
ART=['/assets/experiment_rig.svg','/assets/board.svg','/assets/experiment_rig.svg','/assets/experiment_network.svg','/assets/experiment_export.svg','/assets/experiment_topologies.svg']
SHORT=['Change speed, load, fault and noise.','Compare Python and physical FPGA.','Replay measured MAT recordings.','Inspect quantisation and arithmetic.','Collect and analyse evidence.','Compare models on one bitstream.']
CAP=['Illustrative motor and bearing artwork.','Original schematic of the FPGA board.','Representative test rig, not a photograph.','Illustrative 8 → 4 → 2 network.','Illustrative export and analysis workflow.','Conceptual runtime model reconfiguration.']
MODES=['Python only · No FPGA required','Python + FPGA','Python or Python + FPGA','Manual feature input','Results export','Python + FPGA']
# Each run has its own evidence; keep the existing artwork and navigation.
SAVE = ['Click Pause and wait for the current inference to finish. Open Performance & validation in a separate tab.', 'In Experiment manager select the experiment just completed (or Follow latest experiment before starting another run). Check its configuration.', 'Return to Main workspace and click Export results. Save the ZIP with a unique experiment name before changing inputs, model or resetting.', 'In Engineering report click Export experiment and analysis JSON to preserve the selected run and its per-inference metadata.']
EXPERIMENTS[0][4][:]=[
'Open Main workspace. Select Virtual in 01 · Input source and Python only in 04 · Execution. Click Reset.',
'Set the baseline:|Condition: healthy|RPM: 1500|Load: 1|Severity: 0|Noise: 0.05',
'Click Step. Inspect Signals / FFT, Features and Neural network scores.',
'Click Run to collect several windows.', *SAVE,
'Click Reset. Select outer condition and Severity 0.5. Repeat the run and evidence collection.',
'For further runs change RPM, Load or Noise one at a time, resetting and exporting separately. Compare score histories and quantisation in Performance & validation.']
EXPERIMENTS[1][4][:]=[
'Connect the Arty A7 and program the compatible bearing_top.bit in Vivado Hardware Manager if needed. Close other serial applications.',
'Enter the actual Serial port in Main workspace (use Discover ports if needed). Click Connect FPGA and check the firmware identifier.',
'Load a compatible model JSON if needed. Click Program model and wait for Model: acknowledged.',
'Select Virtual and Python + FPGA. Click Reset, then Step. Compare both signed scores and reported cycles.',
'Click Run and collect several windows.', *SAVE,
'Open SIM / IMP verification and Latency & throughput. Check comparison count, exact agreement, errors and cycles. Check the workspace for communication errors; missing comparisons are not passes.']
EXPERIMENTS[2][4][:]=[
'Use Official dataset to obtain the Paderborn recordings and extract them locally, retaining original MAT filenames.',
'Select Recorded. Use Open / replace MAT recording to select N09_M07_F10_K001_1.mat. Confirm Active recording, specimen and operating conditions.',
'Select Python only or complete Experiment 2 before selecting Python + FPGA. Click Reset and confirm Next window start sample is 0.',
'Click Step and inspect Signals / FFT, Features and Neural network. Click Run to process the remaining complete windows; the application stops at the recording end.', *SAVE,
'Open Diagnostic performance. Inspect the matrix, ties and signed score margins. For hardware runs also inspect SIM / IMP verification and Latency & throughput.',
'Replace the recording with N09_M07_F10_KA04_1.mat. Confirm the new active specimen and matching operating conditions. Reset, run and repeat all evidence and analysis steps separately.',
'Compare the saved reports for both specimens. Do not interpret two recordings as independent held-out dataset validation.']
EXPERIMENTS[3][4][:]=[
'Select Manual in Input source and Python only initially. Click Reset. Open Features.',
'Enter 0 in each floating-point feature field. Click Step and record the encoded INT8 values and SIM scores. Zero floating-point input need not encode to zero.',
'Change one feature only, for example vibration rms to 0.25, 0.6, 1 and 2 in successive steps if present. Click Step after each change. Keep other inputs fixed.',
'Open Neural network. Set Layer (1-based) to 1, Neuron to 0 and Input to 0. Click Inspect to view weight, bias and host trace.',
'Repeat for another valid neuron or input index.', *SAVE,
'Open Quantisation analysis. Inspect clipping, reconstruction error, activation counts and feature history. Manual inputs have no measured ground truth.',
'If Experiment 2 is complete, select Python + FPGA, click Reset and repeat the same manual vectors. Save separately and check SIM / IMP verification and latency.']
EXPERIMENTS[4]=('Performance, validation and reporting','Analyse experiment evidence using the dedicated dashboard and preserve reproducible results.','At least one completed run from Experiments 1–4; FPGA required only for hardware metrics.','Run → Pause → Performance & validation → Export',[
'Complete a controlled run in Main workspace and Pause. Open Performance & validation in a separate tab; keep Main workspace available for execution.',
'In Experiment manager select Follow latest experiment or a specific experiment ID. Check source, model, execution mode and recording or manual configuration. Use View full experiment configuration or Export full configuration (JSON) for details.',
'Open SIM / IMP verification. Check comparison count, exact agreement, decision agreement, output MAE and maximum error. Python-only hardware metrics are N/A.',
'Open Diagnostic performance. For labelled recorded runs inspect the matrices, ties and signed margins. Manual and virtual inputs do not provide measured ground truth.',
'Open Latency & throughput. Compare reported cycles, derived core latency and host transaction times; ideal rate is not measured end-to-end throughput.',
'Open Quantisation analysis. Inspect clipping, reconstruction errors and feature history; host activations are not FPGA readback.',
'Open FPGA implementation. Review archived Vivado resource, timing and power evidence; it is not live power measurement or proof of the current bitstream identity.',
'Open Metric reference guide for definitions, equations and interpretation. Batch experiments is a placeholder, not an execution tool.',
'Open Engineering report and click Export experiment and analysis JSON. In Main workspace click Export results and save the ZIP separately.',
'For offline analysis extract the ZIP and inspect README.json, sim_imp_score_history.csv and host_feature_history.csv. For Virtual or Recorded runs inspect host_signal_samples.csv and host_fft.csv (latest window only).',
'To revisit a ZIP use Import exported results ZIP in Experiment manager and select the imported experiment. Legacy ZIPs lack reliable per-row context; diagnostic and clock-derived metrics may be unavailable.'], 'Live analysis follows the selected experiment. Imported ZIPs are independent of the current workspace. Missing evidence is shown as N/A rather than a measured zero.','Keep the JSON and ZIP together. Distinguish score parity from diagnostic accuracy and archived implementation evidence from runtime measurements.')
EXPERIMENTS[5][4][:]=[
'Complete Experiment 2. Keep the same programmed bitstream and serial connection throughout this test. Select Manual and Python + FPGA.',
'Use Load model JSON to select build/bearing/topology_search/bearing_model.json (8–4–2). Click Program model and wait for Model: acknowledged. Click Reset.',
'In Features enter zero in every floating-point field and click Step. Record topology, INT8 inputs, both scores and cycles.',
'For a nonzero floating-point feature vector set the first feature to 0.25, then 0.6, clicking Step after each change. Leave other fields at zero. Repeat the zero vector once.', *SAVE,
'Load docs/evidence/fbcm4_historical/fbcm4_8/bearing_model.json (8–8–2). Program model, wait for acknowledgement and Reset. Repeat the same vectors and evidence steps.',
'Repeat with fbcm4_16/bearing_model.json (16–8–2) and optionally fbcm4_24/bearing_model.json (24–16–8–2) under the same historical directory. Set all newly created feature fields explicitly to zero before the first Step.',
'Reload the original 8–4–2 model, Program model, Reset and repeat its original vectors. Compare its results and cycles against the first run.',
'For each saved experiment open SIM / IMP verification and Latency & throughput. Compare all signed scores and check the workspace match status and positive cycle counts. Record any failed programming or inference attempt separately.',
'Do not rebuild or reprogram the bitstream between models. If a model is rejected or communication fails, stop and investigate rather than forcing execution.']
EXPERIMENTS[5]=(*EXPERIMENTS[5][:5], 'Network drawing and feature fields follow the loaded model. Scores and cycles may differ across topologies. Historical models are not qualified diagnostic models. Reloading the original model should reproduce its earlier results.', 'Pass: at least two distinct accepted topologies execute on the unchanged bitstream with matching scores and reported class, positive cycles and no failed attempts. The original model must reproduce its baseline on reload. Different feature dimensions do not establish comparative diagnostic accuracy.')
SHORT[4]='Analyse, validate and export evidence.'
MODES[4]='Live or imported results analysis'
TERMS=['Performance & validation','Experiment manager','SIM / IMP verification','Diagnostic performance','Latency & throughput','Quantisation analysis','FPGA implementation','Metric reference guide','Engineering report','Open / replace MAT recording','Active recording','Discover ports','Main workspace','01 · Input source','04 · Execution','Python + FPGA','Python only','Connect FPGA','Load model JSON','Program model','Open MAT recording','Next window start sample','Official dataset','Signals / FFT','Neural network','Layer (1-based)','Serial port','Export results','Condition','Severity','Features','Recorded','Virtual','Manual','Inspect','Neuron','Input','Reset','Step','Run','Pause','RPM','Load','Noise','SIM','IMP']
def emph(t):
    return re.sub(r'(?<!\w)('+ '|'.join(re.escape(x) for x in sorted(TERMS,key=len,reverse=True))+r')(?!\w)',lambda m:'<strong>'+m[0]+'</strong>',escape(t))
def bullets(t):
    return '<ul>'+''.join('<li>'+emph(x)+'</li>' for x in re.split(r'(?<=\.)\s+(?=[A-Z])',t))+'</ul>'
# Each stage groups complete original instructions; numbering is continuous.
STAGES = [
    [('Prepare and set baseline',2),('Execute baseline',2),('Collect evidence',4),('Repeat and compare',2)],
    [('Connect and configure',3),('Execute hardware test',2),('Collect evidence',4),('Verify results',1)],
    [('Prepare recording',3),('Execute replay',1),('Collect evidence',4),('Analyse and repeat',3)],
    [('Prepare manual inputs',2),('Sweep and inspect arithmetic',3),('Collect evidence',4),('Analyse and repeat on hardware',2)],
    [('Select experiment',2),('Evaluate performance',6),('Export and revisit evidence',3)],
    [('Prepare hardware and model',2),('Execute test vectors',2),('Collect evidence',4),('Reconfigure and repeat',3),('Verify and assess',2)],
]
CSS += """<style>
.exp-detail{container-type:inline-size}.shell .exp-detail .exp-head{background:#222e40;color:white;padding:12px 16px}.shell .exp-detail .exp-head h2{color:white;margin:0 0 5px;font-size:20px!important}.shell .exp-detail .exp-head p{color:#e1e8f1}.shell .exp-detail .exp-card h3{background:transparent;border-bottom:1px solid #dce5ef;font-size:17px!important;margin-bottom:8px}.shell .exp-detail .exp-card{padding:12px}.shell .exp-detail .exp-card h3{margin:-12px -12px 8px;padding:10px 12px}.shell .exp-detail .exp-stage ol>li{padding-bottom:4px}.shell .exp-detail .exp-stage{padding-bottom:8px;margin-bottom:8px}.exp-detail .exp-columns{display:grid;grid-template-columns:minmax(0, 1fr) minmax(0,1.2fr);gap:12px;align-items:start}.exp-detail .exp-stack{display:flex;flex-direction:column;gap:12px;min-width:0}.exp-detail .exp-card{padding:14px}.exp-detail .exp-card h3{font-size:18px}.exp-detail .exp-stage{border-bottom:1px solid #dce5ef;padding:0 0 12px;margin:0 0 12px}.exp-detail .exp-stage:last-child{border:0;padding:0;margin:0}.exp-detail .exp-stage h4{font-size:16px;line-height:1.4;font-weight:700;color:#24466f;margin:0 0 8px;display:flex;align-items:center;gap:8px}.exp-stage-number{background:#e5edf9;border-radius:5px;padding:3px 8px;font-variant-numeric:tabular-nums}.exp-detail .exp-stage ol>li{padding-bottom:7px}.exp-detail .exp-stage ol>li:last-child{padding-bottom:0}.exp-detail .exp-card img{max-height:240px}.exp-detail .exp-card .cols{gap:8px}.exp-detail .exp-card .cols svg{max-height:130px}.exp-detail .exp-flow b{padding:5px 8px}.exp-detail .exp-card code{font-size:.9em;overflow-wrap:anywhere}.exp-detail .exp-head h2{line-height:1.3}.exp-detail .exp-stage ol{padding-left:24px}.exp-detail .exp-models{width:100%;font-size:inherit}.exp-detail .exp-models td{padding:7px 4px}.exp-detail .exp-models td:last-child{text-align:right}.exp-detail .exp-models tr:last-child td{border:0}
@container (max-width:680px){.exp-detail .exp-columns{grid-template-columns:1fr}.exp-detail .exp-card img{max-height:210px}}
@media(max-width:900px){.exp-shell{grid-template-columns:1fr}.exp-nav{position:static}.exp-nav .exp-choice{grid-template-columns:40px minmax(0,1fr);padding:6px}.exp-choice img{width:40px;height:32px}}
</style>"""
def content(i=0):
    title,aim,req,flow,steps,obs,assessment=EXPERIMENTS[i]
    assert sum(n for _,n in STAGES[i]) == len(steps)
    stages=[]; offset=0; number=1
    for k,(heading,count) in enumerate(STAGES[i],1):
        items=[]
        for step in steps[offset:offset+count]:
            parts=step.split('|')
            items.append('<li>'+emph(parts[0])+('<ul>'+''.join('<li>'+emph(x)+'</li>' for x in parts[1:])+'</ul>' if len(parts)>1 else '')+'</li>')
        stages.append(f'<div class="exp-stage"><h4><span class="exp-stage-number">{k:02d}</span>{escape(heading)}</h4><ol start="{number}">{"".join(items)}</ol></div>')
        offset+=count; number+=len(items)
    example=('<div class="cols"><div><b>Healthy example</b>'+wave(False)+'</div><div><b>Damaged example</b>'+wave(True)+'</div></div><p class="note">Illustrative generated signals, not measured results.</p>') if i==0 else '<div class="exp-flow">'+' <span>→</span> '.join('<b>'+escape(x)+'</b>' for x in flow.split(' → '))+'</div>'
    models = '<div class="exp-card"><h3>Models under test</h3><table class="exp-models"><tr><td>Baseline</td><td>8 → 4 → 2</td></tr><tr><td>Historical A</td><td>8 → 8 → 2</td></tr><tr><td>Historical B</td><td>16 → 8 → 2</td></tr><tr><td>Historical C (optional)</td><td>24 → 16 → 8 → 2</td></tr><tr><td>Reload baseline</td><td>8 → 4 → 2</td></tr></table></div>' if i==5 else ''
    return f'''<article class="dm-body exp-detail"><div class="exp-head"><h2>Experiment {i+1} — {escape(title)}</h2><p><b>Objective:</b> {escape(aim)}</p><p><b>Mode:</b> {MODES[i]}</p></div><div class="exp-columns"><div class="exp-stack"><div class="exp-card"><h3>Experiment setup</h3><img src="{ART[i]}" alt="{escape(CAP[i])}"><p class="note">{CAP[i]}</p><h4>Prerequisites</h4>{bullets(req)}</div>{models}<div class="exp-card"><h3>Example results / workflow</h3>{example}</div><div class="exp-card"><h3>Expected observations</h3>{bullets(obs)}</div><div class="exp-card"><h3>Engineering assessment</h3>{bullets(assessment)}</div></div><div class="exp-stack"><div class="exp-card"><h3>Experimental procedure</h3>{"".join(stages)}</div></div></div></article>'''
def render():
    with ui.element('div').classes('exp-shell'):
        with ui.column().classes('exp-nav gap-2'):
            ui.label('Practical experiments').style('font-size:24px;font-weight:700;color:#17354d')
            ui.label('Step-by-step instructions using Main workspace and Performance & validation.').style('font-size:16px')
            choices=[]
            for i,e in enumerate(EXPERIMENTS):
                with ui.element('button').classes('exp-choice'+(' active' if i==0 else '')).props('type=button') as choice:
                    ui.html(f'<img src="{ART[i]}" alt="">',sanitize=False)
                    ui.html(f'<strong>{i+1:02d} {escape(e[0])}</strong><small>{SHORT[i]}</small>',sanitize=False)
                    choice.on('click',lambda i=i:select(i)); choices.append(choice)
        detail=ui.html(content(),sanitize=False).classes('w-full min-w-0')
    def select(i):
        for j,c in enumerate(choices): c.classes(add='active' if j==i else '',remove='active' if j!=i else '')
        detail.set_content(content(i))

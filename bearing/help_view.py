"""High-resolution, source-backed, offline engineering guide for the FBCM_20 hardware baseline.

Reference drawings are newly rendered from code, not copied screenshots. Graphic labels
such as simulated score examples must never be treated as FPGA measurements.
"""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, font
import webbrowser
from PIL import Image, ImageTk

IP_URL='https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator'
DATA_URL='https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download'
REPO_URL='https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring'
ASSET=Path(__file__).parent/'help_assets'/'hires'

PAGES={'System overview': ('PROJECT PURPOSE\nThis application demonstrates deployment and verification of an independently developed, reusable configurable neural-network FPGA accelerator. Bearing Healthy/Damaged classification is an experimental test workload for the IP, NOT an industrial bearing-diagnosis product.\n\nThe network does not simulate bearing motion, reconstruct 3D vibrations, predict vibration from electrical current, estimate damage severity, or calculate remaining useful life.\n\nTWO DIFFERENT MEANINGS OF SIMULATION\n• Virtual motor: a laptop-side illustrative vibration/current signal generator. Values are uncalibrated.\n• SIM/Python: the bit-exact integer neural-network reference. It receives the same encoded features as IMP/FPGA; it is not a physical bearing simulator.\n\nEXPECTED OUTPUTS\nTwo signed INT8 classification scores (class 0 Healthy and class 1 Damaged), predicted class and FPGA clock-cycle count. Scores are not probabilities or percentages. Exact Python/FPGA numerical agreement validates the tested IP computations, not the physical condition of a bearing.\n\nSOURCE OF THE ACCELERATOR\nThe reusable IP originates from the public FPGA-Configurable-Neural-Accelerator repository. View the actual source using the "Neural accelerator IP" link at the top of this guide.', ('01_system_flow',)), 'Bearing & sensors': ('SOURCE RECORDINGS AND SYNTHETIC STIMULUS\nRecorded mode reads local Paderborn MAT recordings and selects vibration_1 and phase_current_1. It does not automatically infer the full three-axis vibration of a bearing. Virtual mode generates laptop-side vibration and motor-current waves; the knobs control a hypothetical test scenario, not the final hardware classification directly.\n\nBEARING MECHANICS\nThe outer race, inner race, rolling elements and cage are distinct components. Local defects can produce repetitive impacts as rolling contacts pass the damaged region. Motor current can carry indirect signatures of mechanical loading. Neither channel alone uniquely identifies a fault location. The bundled classifier is binary, not a fault-location classifier.\n\nEXPERIMENTAL SOURCE\nPaderborn University Bearing Data Center. Original MAT data are downloaded separately from the official source. The repository should not silently bundle the full raw dataset. Review its licensing and trained-model distribution permissions, especially before public or commercial release.', ('13_bearing',)), 'Signal processing': ('THE EIGHT INPUTS OF THE BUNDLED MODEL\nVibration: RMS, standard deviation, crest factor and excess kurtosis.\nMotor current: RMS, standard deviation, crest factor and high-band power fraction (4–12 kHz in the existing feature implementation).\n\nAll eight values are scalars derived from one signal window, not eight independent sensing axes. RMS and SD retain the underlying source units; crest factor, excess kurtosis and spectral power fraction are dimensionless.\n\nOTHER NETWORK CONFIGURATIONS\nThe accelerator accepts more features and other topologies. The trained JSON determines the actual input feature order, calibration constants and topology. The eight-input picture is an accurate illustration of the bundled 8–4–2 example, not a fixed limit of the RTL IP.\n\nWINDOWS\nFor the measured-data feature pipeline the documented default is 8,192 samples at 64 kHz (128 ms), without overlap at the default stride. Training windows from a physical bearing are correlated; validation should group by physical bearing.\n\n\nTime-domain vibration and motor-current plots and their FFTs are computed on the host. Only quantised feature vectors pass to the neural accelerator. A blank or flat feature history simply means there is not yet enough window history or the feature is nearly constant.\n\n', ('02_signals_and_scope', '04_feature_equations')), 'AI & training': ('OFFLINE TRAINING AND MODEL EXPORT\nMeasured labelled feature windows are used for offline supervised training on the host. The exported JSON stores feature order, training-derived centres/scales, topology, signed INT8 weights, signed INT32 biases and arithmetic shift.\n\nThe bundled example is 8 → 4 → 2, with 40 weights, six biases and shift 5. This is a model-specific value, not a constant hardwired into the neural IP. Additional supported models may use 16 or 24 features and more hidden layers.\n\nWHAT HAPPENS WHEN YOU CLICK "PROGRAM MODEL"\nThe GUI sends the exported model’s topology and coefficients to the FPGA over USB UART. This is model loading, NOT training. After model programming, each inference sends the same encoded feature vector to both the laptop reference and the FPGA implementation.\n\nDATA VALIDITY\nThe included model describes its quality as experimental_quality_not_accepted. Evaluation must hold physical bearing groups out of model selection and report false-alarm and missed-detection rates. The successful 1,024-vector FPGA parity run is not an accuracy test for unseen real bearings.\n\nMATHEMATICAL PIPELINE\nInputs f are transformed by training-derived calibration centre c and scale s into signed INT8 feature activations. The model’s quantisation parameters and order come from its JSON, and the host must apply the same rule used during training.\n\nFor every neuron, the accelerator computes signed INT8 × INT8 products and adds them with signed 32-bit accumulator semantics and INT32 bias. The accumulation is then arithmetically shifted by the exported shift, saturated to signed INT8 and optionally passed through hidden-layer ReLU. The output layer does not use ReLU.\n\nPREDICTED CLASS\nThe largest signed output logit selects the class; equal logits select the lower class index (class 0, Healthy). For two classes the displayed score margin equals Damaged logit minus Healthy logit. Negative or zero margin corresponds to Healthy; positive margin corresponds to Damaged.\n\n', ('14_training', '03_nn_topology', '05_fixed_point_math')), 'FPGA architecture': ('PLATFORM AND REUSABLE IP\nAMD/Xilinx Artix-7 XC7A35T (Arty A7-35T), 100 MHz. The reusable IP supports runtime topology changes, signed INT8 multiplication, signed INT32 accumulation, fixed-point scaling, BRAM coefficient storage, hidden ReLU, and final argmax.\n\nPHYSICAL DATA FLOW\nHost GUI → 115,200 baud USB UART → UART PHY → command bridge → AXI4-Lite configuration and AXI4-Stream inference → bearing AXI wrapper → neural accelerator core → signed logits/class/cycle count.\n\nCONFIGURATION VS PROGRAMMING\nProgramming an FPGA bitstream through Vivado configures the logic. Programming a *model* in the GUI loads topology, weights and biases into that already configured logic. Both actions are required for FPGA inference after reset.\n\nSOURCE REPOSITORIES\nNeural IP: https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator\nBearing application: https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring\nThe separate protected IP copy was integrated into this design and subsequently revised for pipeline and reset engineering. Do not assume the bearing project copy is byte-identical to the unmodified upstream source.\n\nLATEST TESTED RTL BASELINE: FBCM_20\nEight explicitly instantiated DSP48E1 multipliers. The routed netlist report confirms AREG = BREG = MREG = PREG = 1 on all eight lanes. Each stage is clocked; the controller aligns BRAM output, activation, multiplication and accumulation.\n\nPRESERVED ARITHMETIC CONTRACT\nSigned INT8 inputs and weights, 32-bit accumulation and bias, arithmetic shift, saturation, hidden ReLU and output argmax. Generic RTL is available for software simulation; hardware-specific primitives require Vivado/UNISIM verification.\n\nIMPLEMENTATION EVIDENCE\nFBCM_20: 8 DSP48E1, 8 BRAM18 equivalents, 2,635 LUTs and 1,604 flip-flops. At the 100 MHz target, the recorded setup slack is +1.112 ns, hold slack +0.031 ns, routed nets 3,711/3,711, zero DRC violations, one unused-sequential-element synthesis warning.\n\nENGINEERING LIMITS\nZero DRC warnings does not by itself prove full constraint sign-off. The reviewed methodology file lists TIMING-18 warnings on external non-synchronous I/O and a minor RAM retargeting advisory. External timing exception changes must be verified against the fresh implementation; do not present the device as a certified safety system.', ('09_uart_axi', '06_dsp_pipeline')), 'Verification': ('TESTS ACTUALLY RECORDED ON THE FBCM_20 BOARD\nFirmware identifier: 0x00140001. The local hardware script compares exact signed logits and classifications across four topologies: 8–16–8–2, 8–4–2, 16–16–8–2 and 24–16–8–2. All 1,024 cases passed in the user-recorded run.\n\nRTL REGRESSION\n48 original Python-golden IP cases, NPU corner cases, 11 active-cycle reset interruption points, configuration tracking, 4,096 AXI golden vectors, three dynamic AXI topologies, 640 independent dynamic cases in five topologies, UART smoke and 64 end-to-end UART vectors.\n\nMEASURED CORE LATENCIES (100 MHz)\n8–4–2: 68 cycles (0.68 microseconds)\n8–16–8–2: 352 cycles (3.52 microseconds)\n16–16–8–2: 480 cycles (4.80 microseconds)\n24–16–8–2: 608 cycles (6.08 microseconds)\nThese are core-only timings, excluding USB serial transfer, model loading and feature extraction. Cycle counts were constant within each tested topology.\n\nWHAT REMAINS UNPROVEN\nSensor calibration, accuracy on unseen real bearings, operating-condition generalisation, lifetime prediction, real-time monitoring under industrial noise or faults, and formal safety validation. This guide distinguishes illustrative figures from measured engineering evidence.', ('10_verification', '12_latency')), 'Operation': ('START THE GUI\nFrom the extracted project root:\npy -m pip install -r bearing/requirements.txt\npy -m bearing.monitor\n\nRUN PYTHON UNIT AND RTL CHECKS\npy -m unittest discover -s tests -p "test_*.py" -v\nIn WSL: bash scripts/test_reliability.sh\nThe portable HDL regression is not a substitute for testing an explicitly instantiated DSP48E1 against AMD simulation libraries or on physical hardware.\n\nCONFIGURE AND CONNECT\n1. Open Vivado, build the project, inspect timing and DRC.\n2. Generate and program the FPGA bitstream. The Arty status LEDs are an illustration of logical status in the GUI, not individually verified physical LED pin states.\n3. Select COM port, click Connect FPGA and confirm firmware identity.\n4. Load the model JSON, then Program model. After reset, reload the model.\n5. Run continuously; Pause stops after the current transaction. Step while paused processes one window and stays paused. Reset clears history and returns to the initial window. Open experimental recording (.mat) selects a local Paderborn file. Run uses Python alone unless a model is programmed on the FPGA.\n\nCOMPARE AND EXPORT\nThe feature histories are shared host-computed inputs. The blue SIM and orange IMP panels show Python-reference and physical-FPGA scores. Export writes a ZIP with CSV files for host vibration/current samples, host FFTs, feature histories and paired SIM/FPGA score histories plus source metadata. It does not retrain or export a new model. The raw signal / FFT tab is a separate host-side engineering view.\n\nRELEASE HYGIENE\nKeep the FBCM_20 hardware-tested baseline intact. This GUI/help update does not change RTL, firmware or model weights. Re-run Python GUI tests locally before adopting this version.\n\nINTERACTIVE INSPECTION\nClick a line to view loaded weight, source/destination, signed representation and hardware memory address. Click a neuron to view feature calibration, quantised activation, bias, weighted products and signed accumulation when known. Any intermediate layer activations come from the HOST reference model, not hardware readback.\n\nWEIGHT AND ACTIVITY DISPLAY\nThe optional Weights toggle colours positive weights blue and negative weights orange; thickness encodes magnitude. Activity mode dims host-estimated zero activations. These are inspection views, not fault classification confidence or measured signal strength.', ('07_inspector',))}

def _font(parent,size,bold=False):return ('Segoe UI',size,'bold' if bold else 'normal')

def show_help(parent):
    win=tk.Toplevel(parent)
    win.title('Engineering guide | FBCM_20 neural IP deployment')
    win.geometry('1450x900');win.minsize(960,650);win.configure(bg='#eaf0f6')
    controls=ttk.Frame(win,padding=(16,12));controls.pack(fill='x')
    tk.Label(controls,text='BEARING MONITOR  /  ENGINEERING GUIDE',font=_font(win,14,True),fg='#183952',bg='#eaf0f6').pack(side='left')
    ttk.Button(controls,text='Neural accelerator IP · GitHub',command=lambda:webbrowser.open(IP_URL)).pack(side='right',padx=3)
    ttk.Button(controls,text='Paderborn dataset',command=lambda:webbrowser.open(DATA_URL)).pack(side='right',padx=3)
    ttk.Button(controls,text='Bearing repository',command=lambda:webbrowser.open(REPO_URL)).pack(side='right',padx=3)
    toolbar=ttk.Frame(win,padding=(16,0));toolbar.pack(fill='x')
    ttk.Label(toolbar,text='Original vector diagrams · click to zoom · available as SVG files in help_assets/hires').pack(side='left')
    tabs=ttk.Notebook(win);tabs.pack(fill='both',expand=True,padx=14,pady=(6,12))
    galleries=[]
    def bind_wheel(widget,target):
        def wheel(e):
            n = -1 if getattr(e,'num',0)==4 else 1 if getattr(e,'num',0)==5 else -int(e.delta/120) or (-1 if e.delta>0 else 1)
            target.yview_scroll(n*3,'units')
            return 'break'
        for seq in ('<MouseWheel>','<Button-4>','<Button-5>'):
            widget.bind(seq,wheel)

    def open_diagram(path):
        zoomwin=tk.Toplevel(win);zoomwin.title(path.stem.replace('_',' ').capitalize());zoomwin.geometry('1240x820');zoomwin.minsize(650,500)
        top=ttk.Frame(zoomwin,padding=10);top.pack(fill='x')
        ttk.Label(top,text='Resolution-independent SVG supplied with project  ·  PNG view at native resolution',font=_font(win,11)).pack(side='left')
        zoom=tk.IntVar(value=100)
        ttk.Scale(top,from_=35,to=160,variable=zoom,orient='horizontal',length=220).pack(side='right',padx=10)
        ttk.Label(top,text='Zoom').pack(side='right')
        area=tk.Frame(zoomwin,bg='white');area.pack(fill='both',expand=True)
        canvas=tk.Canvas(area,bg='white',highlightthickness=0);vs=ttk.Scrollbar(area,orient='vertical',command=canvas.yview);hs=ttk.Scrollbar(area,orient='horizontal',command=canvas.xview)
        canvas.configure(xscrollcommand=hs.set,yscrollcommand=vs.set);vs.pack(side='right',fill='y');hs.pack(side='bottom',fill='x');canvas.pack(fill='both',expand=True)
        with Image.open(path) as im: orig=im.convert('RGB')
        item=canvas.create_image(0,0,anchor='nw');ref=[]
        def redraw(_=None):
            scale=zoom.get()/100
            target=(max(1,round(orig.width*scale)),max(1,round(orig.height*scale)))
            photo=ImageTk.PhotoImage(orig.resize(target,Image.Resampling.LANCZOS),master=zoomwin)
            ref[:]=[photo];canvas.itemconfigure(item,image=photo);canvas.configure(scrollregion=(0,0,*target))
        bind_wheel(canvas,canvas)
        zoom.trace_add('write',lambda *_:redraw())
        # Start with image fitted to the window, not stretched.
        zoom.set(min(100,max(35,round(1100/orig.width*100))))
        zoomwin._figure_ref=ref
        return zoomwin
    for title,(content,figures) in PAGES.items():
        page=ttk.Frame(tabs,padding=10);tabs.add(page,text=title)
        page.columnconfigure(0,weight=4);page.columnconfigure(1,weight=6);page.rowconfigure(0,weight=1)
        left=ttk.Frame(page);left.grid(row=0,column=0,sticky='nsew',padx=(0,7))
        right=ttk.Frame(page);right.grid(row=0,column=1,sticky='nsew',padx=(7,0))
        text=tk.Text(left,wrap='word',font=_font(win,11),bg='white',fg='#243a4e',padx=22,pady=22,relief='flat',width=1,spacing1=3,spacing2=6,spacing3=9)
        text.tag_configure('section',font=_font(win,12,True),foreground='#1a526d',spacing1=15,spacing3=10)
        text.tag_configure('body',spacing1=3,spacing3=9)
        text.tag_configure('bullet',lmargin1=10,lmargin2=25,spacing1=3,spacing3=6)
        ts=ttk.Scrollbar(left,command=text.yview);text.configure(yscrollcommand=ts.set)
        ts.pack(side='right',fill='y');text.pack(side='left',fill='both',expand=True)
        for row in content.splitlines():
            label='section' if row.strip() and row==row.upper() and any(ch.isalpha() for ch in row) else 'bullet' if row.startswith('•') else 'body'
            text.insert('end',row+'\n',label)
        text.configure(state='disabled')
        gallery=tk.Text(right,wrap='none',bg='white',relief='flat',padx=8,pady=16,width=1,spacing3=8)
        gs=ttk.Scrollbar(right,command=gallery.yview);gallery.configure(yscrollcommand=gs.set)
        gs.pack(side='right',fill='y');gallery.pack(side='left',fill='both',expand=True)
        gallery.tag_configure('cap',font=_font(win,12,True),foreground='#184763',spacing1=8,spacing3=8)
        gallery.tag_configure('hint',font=_font(win,9),foreground='#698095',spacing3=16)
        bind_wheel(gallery,gallery)
        thumbnails=[]
        for name in figures:
            path=ASSET/(name+'.png')
            try:
                with Image.open(path) as im: source=im.convert('RGB')
                gallery.insert('end',name.split('_',1)[-1].replace('_',' ').title()+'\n','cap')
                label=tk.Label(gallery,bg='white',cursor='hand2',borderwidth=0)
                label.bind('<Button-1>',lambda e,p=path:open_diagram(p))
                gallery.window_create('end',window=label)
                bind_wheel(label,gallery)
                gallery.insert('end','\nClick image to inspect full-resolution figure\n','hint')
                thumbnails.append((label,source))
            except (OSError,tk.TclError):gallery.insert('end','Figure could not be loaded.\n')
        gallery.configure(state='disabled')
        galleries.append((gallery,thumbnails))
    def redraw(event=None):
        for gallery,thumbs in galleries:
            width=gallery.winfo_width()-48
            if width<60:continue
            for label,source in thumbs:
                old=getattr(label,'_width',None)
                if old==width:continue
                height=max(1,round(source.height*width/source.width))
                photo=ImageTk.PhotoImage(source.resize((width,height),Image.Resampling.LANCZOS),master=win)
                label.configure(image=photo);label._ref=photo;label._width=width
    for gallery,_ in galleries: gallery.bind('<Configure>',redraw)
    tabs.bind('<<NotebookTabChanged>>',redraw)
    ttk.Button(win,text='Close guide',command=win.destroy).pack(pady=(0,10))
    win.after(200,redraw)
    return win

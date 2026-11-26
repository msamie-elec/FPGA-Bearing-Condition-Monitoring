"""Offline engineering guide, independent of hardware and model availability."""
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

PAGES = {
'Overview': '''FPGA BEARING CONDITION MONITOR
Industrial motivation: detect abnormal bearing behaviour from vibration and motor current for condition-based maintenance. This is an engineering demonstrator, not a certified protection or remaining-life estimator.

SYSTEM DATA FLOW
Measured MAT recording / virtual motor → laptop signal processing → selected features → model calibration and INT8 encoding → USB UART → AXI bridge → neural accelerator → signed logits, class and cycle count → dashboard.
Training runs offline on the laptop. FPGA inference uses the exported weights, biases and arithmetic shift; it does not train the network. The dashboard diagram follows the loaded model, not necessarily the model programmed into hardware.''',
'Mechanical': '''ROLLING ELEMENT BEARINGS
The inner race rotates with the shaft; the outer race supports the housing; rolling elements and cage maintain separation and transmit load. Local damage can excite repeated impacts and structural resonances. Inner-race, outer-race, ball and cage faults are distinct mechanical scenarios.

VIRTUAL TEST RIG
Rotation frequency fr = RPM / 60. For N rolling elements, diameter/pitch ratio r and contact angle a, let q = r cos(a).
Outer race BPFO = N fr (1-q)/2
Inner race BPFI = N fr (1+q)/2
Ball spin BSF = fr (1-q²)/(2r)
Cage FTF = fr (1-q)/2
These ideal formulas assume fixed geometry and no slip. The simulator uses repeated damped vibration pulses, shaft-rate modulation for inner-race faults, an illustrative electrical carrier and seeded noise. Load and severity are dimensionless knobs, not calibrated force or damage size. Current and vibration are arbitrary units in virtual mode. Virtual scenarios are not measured diagnostic ground truth.
See docs/BEARING_MODEL.md for assumptions.''',
'Experimental data': '''PADERBORN UNIVERSITY BEARING DATA CENTER
Source: https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download
Original experiment paper: https://mb.uni-paderborn.de/fileadmin-mb/kat/PDF/Veroeffentlichungen/20160703_PHME16_CM_bearing.pdf
The source experiment uses a motor/drivetrain and test bearing with vibration and motor-current recordings under different operating conditions. Healthy and damaged physical specimens are identified by bearing ID. The official label manifest is bearing/paderborn_labels_official.csv. Consult the original paper for rig geometry, damage creation and exact instrumentation; the virtual rig does not reproduce them exactly.

LOCAL DATA AUDIT (FBCM_4 user run)
30 physical bearings, 2,399 readable MAT recordings, 74,374 extracted windows. One unreadable KA08 recording was excluded; two of the 32 source bearings are absent. Windows from a bearing are correlated, not independent specimens. Keep raw archives local and respect the source licence (CC BY-NC 4.0 as documented by the project).
Recorded mode replays actual MAT windows; Virtual mode generates synthetic signals; Manual mode accepts hypothetical features.''',
'AI and training': '''FEATURES AND TRAINING
The laptop extracts RMS, standard deviation, crest factor, kurtosis and spectral power fractions; the advanced 24-feature bank adds skewness, spectral entropy, centroid, vibration bands, Hilbert envelope statistics and current bands. Display spectra use Hann-window amplitude scaling. Training and replay share the feature definitions.
Models use dense layers with hidden ReLU and two output logits (healthy/damaged). Training searches candidate topologies and solvers. Calibration uses training-only median and robust scale; input values are rounded and saturated to signed INT8. Export includes feature order, topology, weights, INT32 biases and shift. The integer reference applies arithmetic right shift, saturation and lowest-index argmax on ties.

VALIDATION
Split by physical bearing, never by random windows. Keep reserved test bearings out of optimisation. FBCM_4 development mean balanced accuracy: 8 features 73.90%, 16 features 78.27%, 24 features 80.03%. The 24–16–8–2 model has 528 weights and 26 biases. Worst fold approximately 50%; models remain experimental, not accepted. Some L-BFGS runs reached iteration limits. Numerical agreement is not diagnostic accuracy.''',
'FPGA and IP': '''HARDWARE ARCHITECTURE
Target: Arty A7-35T, 100 MHz design clock. The reusable neural accelerator from the earlier project supports up to four dense layers, up to 32 inputs and hidden neurons, and up to eight outputs. Eight shared signed INT8 multiply lanes, INT32 accumulation, BRAM weight storage, configurable shift, saturation, ReLU and argmax implement inference. Runtime model memory must be programmed after reset.

USB UART (115200) → UART command bridge → AXI4-Lite control / AXI4-Stream data → bearing_axi_npu → protected npu_accelerator_ip.
AXI-Lite buffers address and data independently; model loading checks unique weight and bias addresses. AXI-Stream uses valid/ready and TLAST; the result contains signed logits, class, error and cycle count. Cycle count excludes UART transfer time.
FBCM5 adds runtime topology registers and variable-width inference. RTL regression passed (4,096 AXI vectors, three dynamic topologies and 64 UART end-to-end vectors across four models). Physical validation remains pending. Eight-input UART uses streaming; other widths use AXI-Lite staging. Do not bypass the version check. See docs/AXI_INTERFACE_SPEC.md.''',
'Setup and testing': '''STEP 1 — From the project root in PowerShell install dependencies:
py -m pip install -r bearing/requirements.txt
py -m pip install pyserial
STEP 2 — Run software regression:
py -m unittest discover -s tests -p "test_*.py" -v
STEP 3 — Run RTL regression in WSL:
wsl -d Ubuntu-24.04 bash scripts/test_axi.sh
wsl -d Ubuntu-24.04 bash scripts/test_uart_e2e.sh
STEP 4 — Extract and train (raw MAT files already unpacked):
py -m bearing.measured_features --input data/bearing/raw --output build/bearing/features_advanced.csv --advanced
py -m bearing.optimise --features build/bearing/features_advanced.csv --baseline build/bearing/topology_search/bearing_model.json --output build/bearing/fbcm5_24 --feature-count 24
STEP 5 — Launch dashboard: py -m bearing.monitor
Load bearing_model.json, select Recorded and open a MAT file, Update, then Python inference. Virtual and Manual modes are useful for functional checks, not accuracy claims.
STEP 6 — In Vivado Tcl console from project root: source vivado/build_bearing.tcl
Inspect timing, DRC and utilisation reports before generating bitstream. Program the Arty A7-35T using Hardware Manager. Confirm COM port, Connect, Load a compatible model, Program model, FPGA comparison. Compare both signed logits and class; export history. A nonmatching result is a failure. Physical validation and timing closure remain pending for this application.'''
}

from pathlib import Path

FIGURES = {
    'Overview': ('overview',), 'Mechanical': ('mechanical','simulation'),
    'Experimental data': ('measurement',), 'AI and training': ('training','assessment'),
    'FPGA and IP': ('fpga',), 'Setup and testing': ('verification',),
}

def show_help(parent):
    win = tk.Toplevel(parent)
    win.title('Engineering guide — Bearing condition monitor')
    win.geometry('1000x720'); win.minsize(700, 480)
    style = ttk.Style(win)
    style.configure('Guide.TNotebook.Tab', font=('Segoe UI', 9), padding=(8, 4))
    controls = ttk.Frame(win, padding=(8, 4)); controls.pack(fill='x')
    ttk.Label(controls, text='Diagram size:').pack(side='left')
    zoom = tk.StringVar(win, 'Compact')
    selector = ttk.Combobox(controls, textvariable=zoom, values=('Compact', 'Medium', 'Full size'), state='readonly', width=12)
    selector.pack(side='left', padx=6)
    tabs = ttk.Notebook(win, style='Guide.TNotebook'); tabs.pack(fill='both', expand=True, padx=8, pady=4)
    pages = []
    for name, content in PAGES.items():
        page = ttk.Frame(tabs, padding=5); tabs.add(page, text=name)
        page.columnconfigure(0, weight=1, uniform='guide')
        page.columnconfigure(1, weight=1, uniform='guide')
        page.rowconfigure(0, weight=1)
        left = ttk.Frame(page); left.grid(row=0, column=0, sticky='nsew', padx=(0, 6))
        right = ttk.Frame(page); right.grid(row=0, column=1, sticky='nsew')
        text = tk.Text(left, wrap='word', font=('Segoe UI', 10), padx=12, pady=8, background='white', foreground='#24384a', width=1)
        scroll = ttk.Scrollbar(left, command=text.yview); text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y'); text.pack(side='left', fill='both', expand=True)
        text.tag_configure('heading', font=('Segoe UI', 11, 'bold'), spacing1=6)
        for line in content.splitlines():
            text.insert('end', line + '\n', 'heading' if line.isupper() else ())
        text.configure(state='disabled')
        gallery = tk.Text(right, wrap='none', background='white', padx=6, pady=6, width=1)
        vs = ttk.Scrollbar(right, command=gallery.yview); gallery.configure(yscrollcommand=vs.set)
        vs.pack(side='right', fill='y'); gallery.pack(side='left', fill='both', expand=True)
        gallery.tag_configure('figure', justify='center')
        images = []
        for figure in FIGURES[name]:
            path = Path(__file__).parent / 'help_assets' / (figure + '.png')
            try:
                with Image.open(path) as source:
                    original = source.convert('RGB')
                image = ImageTk.PhotoImage(original.resize((1, 1)), master=win)
                start = gallery.index('end-1c')
                image_name = gallery.image_create('end', image=image, padx=2, pady=4)
                gallery.tag_add('figure', start, 'end-1c')
                gallery.insert('end', '\n', 'figure')
                images.append([image_name, original, image, 1])
            except (tk.TclError, OSError):
                gallery.insert('end', f'[Illustration unavailable: {figure}]\n')
        gallery.configure(state='disabled')
        pages.append((gallery, images))
    def refresh(event=None):
        dpi = win.winfo_fpixels('1i') / 96
        target = round({'Compact': 580, 'Medium': 760, 'Full size': 1000}[zoom.get()] * dpi)
        for gallery, images in pages:
            available = gallery.winfo_width() - 24
            if available < 40:
                continue
            width = min(target, available)
            for item in images:
                name, original, previous, old_width = item
                if width == old_width:
                    continue
                height = max(1, round(original.height * width / original.width))
                image = ImageTk.PhotoImage(original.resize((width, height), Image.Resampling.LANCZOS), master=win)
                gallery.image_configure(name, image=image)
                item[2:] = [image, width]
    selector.bind('<<ComboboxSelected>>', refresh)
    for gallery, _ in pages:
        gallery.bind('<Configure>', refresh)
    tabs.bind('<<NotebookTabChanged>>', refresh)
    win._help_pages = pages
    ttk.Button(win, text='Close', command=win.destroy).pack(pady=5)
    return win

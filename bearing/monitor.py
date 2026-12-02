"""Three-mode local monitor; launch python -m bearing.monitor."""
from .display import enable_high_dpi
enable_high_dpi()
import tkinter as tk
import time
import webbrowser
from tkinter import ttk, filedialog, messagebox, font
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .analysis import analyze_simulation
from .simulator import BearingConfig, CONDITIONS
from .measured import read_recording, replay_window
from .features import FEATURE_NAMES
from .model_io import read_model, reference_prediction
from .axi_application import program, compare
from host.bearing_axi_serial import BearingAxiBoard, verify_firmware

class Monitor(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('FPGA bearing monitor — FBCM_25 GUI / FBCM_20 firmware')
        self.model=None; self.board=None; self.loaded=False; self.record=None; self.pool=ThreadPoolExecutor(1); self.busy=False
        self.mode=tk.StringVar(value='Virtual'); self.condition=tk.StringVar(value='healthy'); self.status=tk.StringVar(value='No model loaded'); self.port=tk.StringVar(value='COM4'); self.offset=tk.IntVar(value=0)
        self._icon=tk.PhotoImage(file=str(Path(__file__).parent/'help_assets'/'app_icon.png')); self.iconphoto(True,self._icon)
        if self.tk.call('tk','windowingsystem')=='win32': self.iconbitmap(str(Path(__file__).parent/'help_assets'/'app_icon.ico'))
        self.geometry('1640x920'); self.minsize(1210,730)
        self.configure(bg='#e8eef3'); self.playing=False; self.tick_id=None; self.phase=0.; self.analysis=None; self.history=[]; self.winner=None; self.frame_index=0
        self.feature_history=[]; self.trace_data=None; self.selection=None; self.last_ok=0.; self.firmware=None; self.pairs=[]; self.mismatches=0; self.auto_compare=tk.BooleanVar(value=True)
        self.result=tk.StringVar(value='Awaiting model'); self.hw=tk.StringVar(value='Disconnected'); self.source=tk.StringVar(value='Virtual stimulus — not measured data')
        # Native DPI awareness is enabled before the root window is created.
        # Set larger type explicitly so Windows users do not see miniature labels.
        for name,pt in [('TkDefaultFont',11),('TkTextFont',11),('TkFixedFont',10),('TkHeadingFont',12),('TkMenuFont',11)]:
            try: font.nametofont(name).configure(size=pt)
            except tk.TclError: pass
        style=ttk.Style(self); style.theme_use('clam'); style.configure('TNotebook.Tab',padding=(12,8),font=('Segoe UI',11)); style.configure('TFrame',background='#e8eef3'); style.configure('TLabelframe',background='#e8eef3'); style.configure('TLabelframe.Label',background='#e8eef3',foreground='#23445d',font=('Segoe UI',12,'bold')); style.configure('TLabel',background='#e8eef3',foreground='#24384a'); style.configure('TButton',padding=(8,4),font=('Segoe UI',10)); style.configure('TCheckbutton',font=('Segoe UI',10))
        header=tk.Frame(self,bg='#17354d');header.pack(fill='x')
        ttk.Button(header,text='Help / Engineering guide',command=self.open_help).pack(side='right',padx=(4,18),pady=16)
        iplink=tk.Label(header,text='Neural accelerator IP  ·  GitHub',font=('Segoe UI',11,'underline'),bg='#17354d',fg='#b9e8fb',cursor='hand2')
        iplink.pack(side='right',padx=16,pady=15)
        iplink.bind('<Button-1>',lambda e:webbrowser.open('https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator'))
        tk.Label(header,text='BEARING CONDITION MONITOR',font=('Segoe UI',22,'bold'),bg='#17354d',fg='white').pack(anchor='w',padx=16,pady=(11,0))
        tk.Label(header,text='Reusable INT8 neural IP  ·  Python reference ↔ physical Artix-7 FPGA',font=('Segoe UI',11),bg='#17354d',fg='#bcd4e5').pack(anchor='w',padx=16,pady=(2,11))
        footer=ttk.Frame(self); footer.pack(side='bottom',fill='x',padx=12,pady=6)
        self.activity_dot=tk.Canvas(footer,width=18,height=18,bg='#e8eef3',highlightthickness=0); self.activity_dot.pack(side='left',padx=(0,6)); self.dot=self.activity_dot.create_oval(3,3,15,15,fill='#8795a1',outline='')
        ttk.Label(footer,textvariable=self.status).pack(side='left',fill='x',expand=True)
        self.activity_label=ttk.Label(footer,text='Idle',width=12,anchor='e'); self.activity_label.pack(side='right')
        body=ttk.Frame(self,padding=8); body.pack(fill='both',expand=True); body.columnconfigure(1,weight=1); body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,width=302); left.grid(row=0,column=0,sticky='ns',padx=(0,8)); mid=ttk.Frame(body); mid.grid(row=0,column=1,sticky='nsew'); right=ttk.Frame(body,width=300); right.grid(row=0,column=2,sticky='ns',padx=(8,0))
        controls=ttk.LabelFrame(left,text='01  Operating conditions',padding=8); controls.pack(fill='x'); ttk.Combobox(controls,textvariable=self.mode,values=['Virtual','Recorded','Manual'],state='readonly',width=22).pack(fill='x'); ttk.Combobox(controls,textvariable=self.condition,values=CONDITIONS,state='readonly').pack(fill='x',pady=4)
        self.rig=tk.Canvas(controls,width=274,height=172,bg='white',highlightthickness=0); self.rig.pack(fill='x')
        self.params={}
        for name,lo,hi,step,default in [('rpm',600,3600,50,1500),('load',.1,2,.05,1),('severity',0,1,.05,.5),('noise',0,1,.01,.05)]:
            v=tk.DoubleVar(value=default); self.params[name]=v; ttk.Label(controls,text=name.upper()).pack(anchor='w'); tk.Scale(controls,variable=v,from_=lo,to=hi,resolution=step,orient='horizontal',bg='#e8eef3',highlightthickness=0,length=180).pack(fill='x')
        ttk.Button(controls,text='Open experimental recording (.mat)',command=self.pick_record).pack(fill='x'); ttk.Label(controls,text='Window start sample').pack(anchor='w'); self.stepper(controls,self.offset,0,10000000,8192).pack(fill='x',pady=(0,4)); row=ttk.Frame(controls); row.pack(fill='x');
        for i,(label,fn) in enumerate([('Pause',self.pause),('Reset',self.reset),('Step',self.step)]):
            row.columnconfigure(i,weight=1,uniform='actions'); ttk.Button(row,text=label,command=fn,width=1).grid(row=0,column=i,sticky='ew',padx=(0,3 if i<2 else 0))
        ttk.Button(controls,text='Dataset source',command=lambda:webbrowser.open('https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter')).pack(fill='x',pady=3)
        ttk.Button(controls,text='Export plotted waves + scores',command=self.export).pack(fill='x',pady=3)
        tabs=ttk.Notebook(mid); tabs.pack(fill='both',expand=True)
        live=ttk.Frame(tabs,padding=6); tabs.add(live,text='02  Live neural network')
        toolbar=ttk.Frame(live); toolbar.pack(fill='x')
        self.sim_plot=tk.BooleanVar(value=True); self.imp_plot=tk.BooleanVar(value=True); self.weight_plot=tk.BooleanVar(value=False); self.activity_plot=tk.BooleanVar(value=True)
        for label,var in [('SIM score history',self.sim_plot),('IMP score history',self.imp_plot),('Weights',self.weight_plot),('Activity',self.activity_plot)]:
            ttk.Checkbutton(toolbar,text=label,variable=var,command=self.refresh_live).pack(side='right',padx=5)
        self.nn=tk.Canvas(live,bg='white',highlightthickness=0,height=430); self.nn.pack(fill='both',expand=True); self.nn.bind('<Configure>',lambda e:self.draw_network())
        self.nn_info=tk.StringVar(); ttk.Label(live,textvariable=self.nn_info).pack(fill='x',pady=4)
        ttk.Label(live,text='Click any neuron or connection for loaded weights and host arithmetic. FPGA internal activations are not read back.').pack(anchor='w',pady=(1,8))
        
        plots=ttk.Frame(tabs,padding=6); tabs.add(plots,text='Raw signals / FFT'); self.fft_range=tk.StringVar(value='Full'); self.fft_log=tk.BooleanVar(value=False); tools=ttk.Frame(plots); tools.pack(fill='x'); ttk.Label(tools,text='FFT range (Hz)').pack(side='left'); selector=ttk.Combobox(tools,textvariable=self.fft_range,values=['Full','500','2000','10000'],state='readonly',width=8); selector.pack(side='left'); selector.bind('<<ComboboxSelected>>',lambda e:self.draw_plots()); ttk.Checkbutton(tools,text='Log magnitude (dB re 1 unit)',variable=self.fft_log,command=self.draw_plots).pack(side='left'); self.canvas=tk.Canvas(plots,background='white',highlightthickness=0); self.canvas.pack(fill='both',expand=True); self.canvas.bind('<Configure>',lambda e:self.draw_plots()); self.provenance=ttk.Label(plots,wraplength=600); self.provenance.pack(fill='x')
        features=ttk.LabelFrame(mid,text='03  Extracted features / manual inputs',padding=6); self.feature_frame=features; self.features=[]
        self.feature_panel=features; self.build_features(FEATURE_NAMES); self.mode.trace_add('write',lambda *_: self.toggle_features())
        fp=ttk.LabelFrame(right,text='04  FPGA setup',padding=8); fp.pack(fill='x')
        self.board_canvas=tk.Canvas(fp,width=245,height=88,bg='white',highlightthickness=0); self.board_canvas.pack(fill='x')
        self.indicators=tk.Label(fp,justify='left',anchor='w',bg='#e8eef3',pady=5); self.indicators.pack(fill='x',pady=4)
        ttk.Label(fp,text='1. Configure FPGA in Vivado first',wraplength=240).pack(fill='x',pady=5)
        ttk.Entry(fp,textvariable=self.port,width=12).pack(fill='x')
        for label,fn in [('2. Connect FPGA',self.connect),('3. Load model',self.pick_model),('4. Program model',self.program_model),('Run',self.start)]:
            ttk.Button(fp,text=label,command=fn).pack(fill='x',pady=3)
        ttk.Label(fp,textvariable=self.hw,wraplength=240).pack(fill='x',pady=4)
        nn=ttk.LabelFrame(right,text='Live classification',padding=8); nn.pack(fill='x',pady=6)
        self.result.set('SIM: —\nIMP: —\nAwaiting inference'); self.result_label=tk.Label(nn,textvariable=self.result,justify='left',anchor='w',height=3,width=25,font=('Segoe UI',10),bg='#e8eef3',fg='#24384a'); self.result_label.pack(fill='x',pady=3)
        ttk.Button(nn,text='Run Python only',command=self.preview).pack(fill='x')
        self.protocol('WM_DELETE_WINDOW',self.close); self.after(100,self.update_signals); self.after(150,self.animate)
    def stepper(self,parent,var,lo,hi,step,width=12):
        frame=ttk.Frame(parent); frame.columnconfigure(0,weight=1)
        entry=ttk.Entry(frame,textvariable=var,width=width); entry.grid(row=0,column=0,sticky='nsew')
        def change(direction):
            try: value=float(var.get())
            except (ValueError,tk.TclError): return
            value=max(lo,min(hi,value+direction*step))
            var.set(int(value) if isinstance(var,tk.IntVar) else format(value,'.12g'))
        for col,label,direction in [(1,'−',-1),(2,'+',1)]:
            ttk.Button(frame,text=label,width=2,command=lambda d=direction:change(d)).grid(row=0,column=col,sticky='ns',padx=(3,0))
        def key(event,direction):
            change(direction); return 'break'
        entry.bind('<Up>',lambda e:key(e,1)); entry.bind('<Down>',lambda e:key(e,-1))
        return frame
    def refresh_activity(self):
        color,label=('#d58a24','Processing') if self.busy else (('#24865d','Monitoring') if self.playing else ('#8795a1','Idle'))
        self.activity_dot.itemconfigure(self.dot,fill=color); self.activity_label.configure(text=label)
    def open_help(self):
        from .help_view import show_help
        if getattr(self, "help_window", None) and self.help_window.winfo_exists():
            self.help_window.lift(); return
        self.help_window=show_help(self)
    def toggle_features(self):
        if self.mode.get()=="Manual": self.feature_frame.pack(fill="x",pady=4)
        else: self.feature_frame.pack_forget()
    def build_features(self,names):
        for child in self.feature_panel.winfo_children(): child.destroy()
        self.features=[]; self.feature_names=tuple(names)
        for i,name in enumerate(names):
            v=tk.StringVar(value='0'); self.features.append(v)
            ttk.Label(self.feature_panel,text=name.replace('_',' ')).grid(row=i//3,column=(i%3)*2,sticky='w')
            self.stepper(self.feature_panel,v,-1e6,1e6,.01,width=9).grid(row=i//3,column=(i%3)*2+1,sticky='ew')
    def animate(self):
        from .dashboard_widgets import rig,network,board
        if self.playing and self.mode.get()=='Virtual':self.phase=(self.phase+self.params['rpm'].get()/1500*.15)%6.283
        virtual=self.mode.get()=='Virtual'; rig(self.rig,self.condition.get() if virtual else '',self.params['severity'].get() if virtual else 0,self.phase); board(self.board_canvas,self.firmware is not None,self.loaded,time.monotonic()-self.last_ok<2); self.indicators.config(text="\n".join((f"{'●' if self.firmware else '○'} Firmware identified",f"{'●' if self.loaded else '○'} Model load acknowledged",f"{'●' if time.monotonic()-self.last_ok<2 else '○'} Recent valid UART"))); self.after(150,self.animate)
    def refresh_live(self):
        self.draw_network()
    def draw_network(self):
        from .live_network import draw
        draw(self)
    def inspect(self, selection):
        from .live_network import inspect
        inspect(self,selection)
    def start(self):
        if not self.model: return self.status.set('Load model first')
        if not self.playing:
            if not self.pairs:self.run_start=time.monotonic()
            self.playing=True; self.refresh_activity(); self.tick()
    def pause(self):
        self.playing=False; self.refresh_activity()
        if self.tick_id is not None:self.after_cancel(self.tick_id); self.tick_id=None
    def reset(self):
        self.pause()
        if self.busy: return self.status.set('Wait for current transaction before reset')
        self.offset.set(0); self.frame_index=0; self.pairs.clear(); self.history.clear(); self.feature_history.clear(); self.trace_data=None; self.mismatches=0; self.winner=None
        self.result.set('SIM: —\nIMP: —\nAwaiting inference'); self.status.set('History cleared'); self.draw_comparison(); self.update_signals()
    def step(self):
        if self.playing or self.busy: return
        if not self.model: return self.status.set('Load model first')
        try: self.process_window()
        except Exception as e: self.status.set(str(e))
    def process_window(self):
        if not self.pairs: self.run_start=time.monotonic()
        self._signals()
        if self.loaded: self.infer(pause=False)
        else: self._preview()
        if self.mode.get()=='Recorded': self.offset.set(self.offset.get()+8192)
        self.frame_index+=1
    def tick(self):
        self.tick_id=None
        if not self.playing:return
        try:
            if not self.model:self.pause(); return
            if not self.busy:self.process_window()
        except Exception as e:self.pause(); self.status.set(str(e)); return
        self.tick_id=self.after(300,self.tick)
    def draw_plots(self):
        from .hires_plots import draw_plots
        draw_plots(self)
    def export(self):
        from .plot_export import export_plots
        path=filedialog.asksaveasfilename(title='Save host waves and SIM/FPGA score history',defaultextension='.zip',filetypes=[('ZIP of CSV plots','*.zip')],initialfile='bearing_monitor_plots.zip')
        if not path:return
        try:
            out=export_plots(path,self.analysis,self.feature_history,self.pairs,self.feature_names,
                             {'mode':self.mode.get(),'firmware':f'0x{self.firmware:08X}' if self.firmware is not None else None,
                              'hardware_pairs':sum(row['fpga'] is not None for row in self.pairs)})
            self.status.set('Exported observed host signals, features and paired output scores: '+str(out))
        except Exception as exc:messagebox.showerror('Export plotted waves',str(exc))
    def guarded(self,fn):
        try: fn()
        except Exception as e: messagebox.showerror('Monitor',str(e))
    def pick_record(self):
        p=filedialog.askopenfilename(filetypes=[('MAT recording','*.mat')]);
        if p: self.guarded(lambda:self.load_record(p))
    def load_record(self,p): self.record=read_recording(Path(p)); self.mode.set('Recorded'); self.offset.set(0); self.update_signals()
    def update_signals(self): self.guarded(self._signals)
    def _signals(self):
        mode=self.mode.get()
        if mode=='Manual': self.analysis=None; self.canvas.delete('all'); self.provenance.config(text='Manual hypothetical features'); return
        if mode=='Virtual': a=analyze_simulation(BearingConfig(condition=self.condition.get(),duration=.128,diameter_ratio=.2324,seed=42+self.frame_index,**{k:v.get() for k,v in self.params.items()}))
        else:
            if self.record is None: raise ValueError('Select MAT recording first')
            a=replay_window(self.record,self.offset.get())
        from .advanced_features import NAMES, extract
        bank=dict(zip(NAMES,extract(a.vibration,a.current,a.sample_rate_hz)))
        for v,name in zip(self.features,self.feature_names): v.set(str(float(bank[name])))
        self.provenance.config(text=f"{a.provenance.get('kind')}: {a.provenance.get('source_file',a.provenance.get('source'))}; units {a.provenance.get('units')}. Editable features are hypothetical if changed.")
        self.analysis=a; self.draw_plots()
    def pick_model(self):
        if self.busy:return
        p=filedialog.askopenfilename(filetypes=[('Model','*.json')]);
        if p:self.guarded(lambda:self.load_model(p))
    def load_model(self,p): self.pairs.clear(); self.feature_history.clear(); self.trace_data=None; self.mismatches=0; self.draw_comparison(); self.model=read_model(p); self.build_features(self.model["feature_names"]); self.update_signals(); self.loaded=False; self.winner=None; self.result.set('SIM: —\nIMP: —\nModel loaded'); self.hw.set('Connected • model not programmed' if self.board else 'Disconnected'); self.draw_network(); self.status.set('Model: '+str(self.model.get('model_status','unknown'))+'; provenance not independently verified')
    def values(self): return [float(v.get()) for v in self.features]
    def run(self,fn,done):
        if self.busy:return
        self.busy=True; self.refresh_activity(); future=self.pool.submit(fn)
        def poll():
            if not future.done(): self.after(50,poll); return
            self.busy=False; self.refresh_activity()
            try:done(future.result())
            except Exception as e:self.pause(); self.loaded=False; self.firmware=None; self.last_ok=0.; self.hw.set('Transaction failed — reconnect'); self.status.set(str(e)+'; reconnect before retrying')
        self.after(50,poll)
    def connect(self):
        if self.busy:return
        port=self.port.get(); self.loaded=False; self.firmware=None; self.last_ok=0.
        def work():
            import serial
            if self.board:self.board.serial.close(); self.board=None
            s=serial.Serial(port,115200,timeout=2,write_timeout=2)
            try:
                b=BearingAxiBoard(s); identity=verify_firmware(b)
                return b,identity
            except Exception:s.close(); raise
        def done(pair):self.board,self.firmware=pair; self.last_ok=time.monotonic(); self.hw.set(f'Firmware 0x{self.firmware:08X} connected'); self.status.set('Board connected; program model')
        self.run(work,done)
    def program_model(self):
        if self.busy:return
        if not self.board or not self.firmware or not self.model:return self.status.set('Connect and load model first')
        self.loaded=False
        def done(_):self.loaded=True; self.last_ok=time.monotonic(); self.hw.set('Model programmed'); self.status.set('Model programmed')
        self.run(lambda:program(self.board,self.model),done)
    def preview(self):
        if not self.model:return self.status.set('Load model first')
        self.pause()
        if not self.busy:self.guarded(self._preview)
    def _preview(self):
        values=self.values(); q,logits,pred=reference_prediction(values,self.model); self.capture(values); self.pairs.append(dict(reference=list(logits),fpga=None,cycles=None,match=None,elapsed=time.monotonic()-getattr(self,'run_start',time.monotonic()))); self.draw_comparison(); self.winner=pred; result=f'SIM: {self.class_name(pred)} {logits}\nIMP: —\nPython only'; self.result.set(result); self.history.append((self.mode.get(),values,result)); self.draw_network(); self.status.set(f"{len(self.pairs)} windows processed | Python only")
    def infer(self,pause=True):
        if not self.loaded:return self.status.set('Program model first')
        def start():
            if pause:self.pause()
            values=self.values(); source=self.mode.get(); self.run(lambda:self.checked_compare(values),lambda r:self.show_result(source,values,r))
        self.guarded(start)
    def checked_compare(self,values):
        if not self.board.read(4)&8: raise RuntimeError('FPGA model not ready; reconnect and program model')
        return compare(self.board,values,self.model)
    @staticmethod
    def class_name(i): return ('Healthy','Damaged')[i] if i in (0,1) else 'Unknown'
    def capture(self,values):
        from .nn_inspector import trace
        self.trace_data=trace(values,self.model); self.feature_history.append(list(values)); self.feature_history=self.feature_history[-100:]; self.draw_network()
    def show_result(self,source,values,r):
        self.capture(values)
        self.last_ok=time.monotonic(); self.pairs.append(dict(r, elapsed=time.monotonic()-self.run_start if hasattr(self,'run_start') else 0)); self.mismatches+=not r["match"]; self.draw_comparison(); self.status.set(f"{sum(p['fpga'] is not None for p in self.pairs)} windows compared | {self.mismatches} mismatches | FPGA {r['cycles']} cycles"); self.winner=r['class']; self.result.set(f'SIM: {self.class_name(r["reference_class"])} {r["reference"]}\nIMP: {self.class_name(r["class"])} {r["fpga"]}\n'+('Match' if r['match'] else 'Mismatch')+f' • {r["cycles"]} cycles'); self.history.append((source,values,r))
    def draw_comparison(self):
        self.draw_network()
    def close(self):
        if self.busy:return self.status.set('Wait for current transaction')
        if self.board:self.board.serial.close()
        self.pool.shutdown(); self.destroy()

if __name__=='__main__': Monitor().mainloop()

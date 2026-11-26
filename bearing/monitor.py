"""Three-mode local monitor; launch python -m bearing.monitor."""
from .display import enable_high_dpi
enable_high_dpi()
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .analysis import analyze_simulation
from .simulator import BearingConfig, CONDITIONS
from .measured import read_recording, replay_window
from .features import FEATURE_NAMES
from .model_io import read_model, reference_prediction
from .axi_application import program, compare
from host.bearing_axi_serial import BearingAxiBoard

class Monitor(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('FPGA bearing monitor — AXI'); self.geometry('1000x850')
        self.model=None; self.board=None; self.loaded=False; self.record=None; self.pool=ThreadPoolExecutor(1); self.busy=False
        self.mode=tk.StringVar(value='Virtual'); self.condition=tk.StringVar(value='healthy'); self.status=tk.StringVar(value='No model loaded'); self.port=tk.StringVar(value='COM4'); self.offset=tk.IntVar(value=0)
        self.geometry('1350x850'); self.minsize(1000,700)
        self.configure(bg='#e8eef3'); self.playing=False; self.tick_id=None; self.phase=0.; self.analysis=None; self.history=[]; self.winner=None; self.frame_index=0
        self.result=tk.StringVar(value='Awaiting model'); self.hw=tk.StringVar(value='Disconnected'); self.source=tk.StringVar(value='Virtual stimulus — not measured data')
        style=ttk.Style(self); style.theme_use('clam'); style.configure('TFrame',background='#e8eef3'); style.configure('TLabelframe',background='#e8eef3'); style.configure('TLabelframe.Label',background='#e8eef3',foreground='#23445d',font=('Segoe UI',10,'bold')); style.configure('TLabel',background='#e8eef3',foreground='#24384a'); style.configure('TButton',padding=5)
        header=tk.Frame(self,bg='#17354d'); header.pack(fill='x'); ttk.Button(header,text='Help / Engineering guide',command=self.open_help).pack(side='right',padx=16,pady=12); tk.Label(header,text='BEARING CONDITION MONITOR',font=('Segoe UI',20,'bold'),bg='#17354d',fg='white').pack(anchor='w',padx=16,pady=(10,0)); tk.Label(header,text='Edge AI  /  UART → AXI → INT8 neural accelerator',bg='#17354d',fg='#bcd4e5').pack(anchor='w',padx=16,pady=(0,10))
        body=ttk.Frame(self,padding=8); body.pack(fill='both',expand=True); body.columnconfigure(1,weight=1); body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,width=300); left.grid(row=0,column=0,sticky='ns',padx=(0,8)); mid=ttk.Frame(body); mid.grid(row=0,column=1,sticky='nsew'); right=ttk.Frame(body,width=290); right.grid(row=0,column=2,sticky='ns',padx=(8,0))
        controls=ttk.LabelFrame(left,text='01  Operating conditions',padding=8); controls.pack(fill='x'); ttk.Combobox(controls,textvariable=self.mode,values=['Virtual','Recorded','Manual'],state='readonly',width=22).pack(fill='x'); ttk.Combobox(controls,textvariable=self.condition,values=CONDITIONS,state='readonly').pack(fill='x',pady=4)
        self.rig=tk.Canvas(controls,width=270,height=145,bg='white',highlightthickness=0); self.rig.pack(fill='x')
        self.params={}
        for name,lo,hi,step,default in [('rpm',600,3600,50,1500),('load',.1,2,.05,1),('severity',0,1,.05,.5),('noise',0,1,.01,.05)]:
            v=tk.DoubleVar(value=default); self.params[name]=v; ttk.Label(controls,text=name.upper()).pack(anchor='w'); tk.Scale(controls,variable=v,from_=lo,to=hi,resolution=step,orient='horizontal',bg='#e8eef3',highlightthickness=0,length=240).pack(fill='x')
        ttk.Button(controls,text='Open MAT recording',command=self.pick_record).pack(fill='x'); ttk.Label(controls,text='Window start sample').pack(anchor='w'); ttk.Spinbox(controls,textvariable=self.offset,from_=0,to=10000000,increment=8192).pack(fill='x'); row=ttk.Frame(controls); row.pack(fill='x');
        for label,fn in [('Start',self.start),('Pause',self.pause),('Reset',self.reset),('Update',self.update_signals)]:ttk.Button(row,text=label,command=fn,width=6).pack(side='left')
        plots=ttk.LabelFrame(mid,text='02  Signal analysis',padding=6); plots.pack(fill='both',expand=True); self.fft_range=tk.StringVar(value='Full'); self.fft_log=tk.BooleanVar(value=False); tools=ttk.Frame(plots); tools.pack(fill='x'); ttk.Label(tools,text='FFT range (Hz)').pack(side='left'); selector=ttk.Combobox(tools,textvariable=self.fft_range,values=['Full','500','2000','10000'],state='readonly',width=8); selector.pack(side='left'); selector.bind('<<ComboboxSelected>>',lambda e:self.draw_plots()); ttk.Checkbutton(tools,text='Log magnitude (dB re 1 unit)',variable=self.fft_log,command=self.draw_plots).pack(side='left'); self.canvas=tk.Canvas(plots,background='white',highlightthickness=0); self.canvas.pack(fill='both',expand=True); self.canvas.bind('<Configure>',lambda e:self.draw_plots()); self.provenance=ttk.Label(plots,wraplength=450); self.provenance.pack(fill='x')
        features=ttk.LabelFrame(mid,text='03  Extracted features / manual inputs',padding=6); features.pack(fill='x',pady=5); self.features=[]
        self.feature_panel=features; self.build_features(FEATURE_NAMES)
        fp=ttk.LabelFrame(right,text='04  FPGA accelerator',padding=8); fp.pack(fill='x'); self.board_canvas=tk.Canvas(fp,width=260,height=120,bg='white',highlightthickness=0); self.board_canvas.pack(fill='x'); ttk.Label(fp,textvariable=self.hw,wraplength=260).pack(fill='x'); ttk.Entry(fp,textvariable=self.port,width=12).pack(fill='x');
        for label,fn in [('Connect',self.connect),('Load model',self.pick_model),('Program model',self.program_model)]:ttk.Button(fp,text=label,command=fn).pack(fill='x',pady=2)
        nn=ttk.LabelFrame(right,text='05  Neural network',padding=8); nn.pack(fill='x',pady=6); self.nn=tk.Canvas(nn,width=260,height=150,bg='white',highlightthickness=0); self.nn.pack(fill='x'); self.nn_info=tk.StringVar(); ttk.Label(nn,textvariable=self.nn_info,wraplength=260).pack(); self.nn.bind('<Configure>',lambda e:self.draw_network()); ttk.Button(nn,text='Python inference',command=self.preview).pack(fill='x'); ttk.Button(nn,text='FPGA comparison',command=self.infer).pack(fill='x'); ttk.Label(nn,textvariable=self.result,wraplength=260).pack(fill='x'); ttk.Button(nn,text='Export inference history CSV',command=self.export).pack(fill='x'); ttk.Label(self,textvariable=self.status,wraplength=1200).pack(fill='x',padx=12,pady=5); self.protocol('WM_DELETE_WINDOW',self.close); self.after(100,self.update_signals); self.after(150,self.animate)
    def open_help(self):
        from .help_view import show_help
        if getattr(self, "help_window", None) and self.help_window.winfo_exists():
            self.help_window.lift(); return
        self.help_window=show_help(self)
    def build_features(self,names):
        for child in self.feature_panel.winfo_children(): child.destroy()
        self.features=[]; self.feature_names=tuple(names)
        for i,name in enumerate(names):
            v=tk.StringVar(value='0'); self.features.append(v)
            ttk.Label(self.feature_panel,text=name.replace('_',' ')).grid(row=i//3,column=(i%3)*2,sticky='w')
            ttk.Spinbox(self.feature_panel,textvariable=v,from_=-1e6,to=1e6,increment=.01,width=9).grid(row=i//3,column=(i%3)*2+1,sticky='ew')
    def animate(self):
        from .dashboard_widgets import rig,network,board
        if self.playing and self.mode.get()=='Virtual':self.phase=(self.phase+self.params['rpm'].get()/1500*.15)%6.283
        virtual=self.mode.get()=='Virtual'; rig(self.rig,self.condition.get() if virtual else '',self.params['severity'].get() if virtual else 0,self.phase); self.draw_network(); board(self.board_canvas,self.board is not None); self.after(150,self.animate)
    def draw_network(self):
        from .dashboard_widgets import network, topology
        sizes=topology(self.model)
        weights=sum(a*b for a,b in zip(sizes,sizes[1:])); biases=sum(sizes[1:])
        self.nn_info.set(('Loaded' if self.model else 'Default / no model')+' • '+'–'.join(map(str,sizes))+f'\n{weights} weights / {biases} biases / INT8')
        network(self.nn,self.winner,self.model)
    def start(self):
        if not self.playing:self.playing=True; self.tick()
    def pause(self):
        self.playing=False
        if self.tick_id is not None:self.after_cancel(self.tick_id); self.tick_id=None
    def reset(self):self.pause(); self.offset.set(0); self.frame_index=0; self.update_signals()
    def tick(self):
        self.tick_id=None
        if not self.playing:return
        try:
            if self.mode.get()=='Manual':self.pause(); return
            self._signals()
            if self.mode.get()=='Recorded':self.offset.set(self.offset.get()+8192)
            self.frame_index+=1
        except Exception as e:self.pause(); self.status.set(str(e)); return
        self.tick_id=self.after(300,self.tick)
    def draw_plots(self):
        c=self.canvas; c.delete('all'); a=self.analysis
        if a is None:return
        w=max(c.winfo_width(),100); h=max(c.winfo_height(),100); band=h/4
        for j,(name,x,y,color) in enumerate([('Vibration • time (s)',a.time,a.vibration,'#2878b5'),('Motor current • time (s)',a.time,a.current,'#159481'),('Vibration FFT • Hz',a.frequency_hz,a.vibration_amplitude,'#2878b5'),('Current FFT • Hz',a.frequency_hz,a.current_amplitude,'#159481')]):
            if j>=2:
                import numpy as np
                if self.fft_range.get()!='Full':
                    keep=x<=float(self.fft_range.get()); x=x[keep]; y=y[keep]
                if self.fft_log.get(): y=20*np.log10(np.maximum(y,1e-12)); name+=' / dB'
            top=j*band; c.create_text(8,top+10,text=name,anchor='w',fill='#24384a'); lo=float(min(y)); hi=float(max(y)); span=max(hi-lo,1e-12); xspan=max(float(x[-1]-x[0]),1e-12); pts=[]
            for i in range(0,len(y),max(1,len(y)//1000)):pts.extend((52+(w-62)*(x[i]-x[0])/xspan,top+band-18-(band-36)*(y[i]-lo)/span))
            c.create_text(48,top+22,text=f'{hi:.3g}',anchor='e'); c.create_text(48,top+band-18,text=f'{lo:.3g}',anchor='e'); c.create_line(52,top+20,52,top+band-18,w-10,top+band-18,fill='#aab8c4'); c.create_text(w-10,top+band-8,text=f'{x[-1]:.3g}',anchor='e'); c.create_line(*pts,fill=color) if len(pts)>=4 else None
    def export(self):
        import csv
        p=filedialog.asksaveasfilename(defaultextension='.csv');
        if p:
            with open(p,'w',newline='') as f:
                writer=csv.writer(f); writer.writerow(['source','features','result']); writer.writerows(self.history)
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
        self.analysis=a; self.winner=None; self.result.set('New window — inference not run'); self.draw_plots()
    def pick_model(self):
        if self.busy:return
        p=filedialog.askopenfilename(filetypes=[('Model','*.json')]);
        if p:self.guarded(lambda:self.load_model(p))
    def load_model(self,p): self.model=read_model(p); self.build_features(self.model["feature_names"]); self.update_signals(); self.loaded=False; self.winner=None; self.result.set('Model loaded — inference not run'); self.hw.set('Connected • model not programmed' if self.board else 'Disconnected'); self.draw_network(); self.status.set('Model: '+str(self.model.get('model_status','unknown'))+'; provenance not independently verified')
    def values(self): return [float(v.get()) for v in self.features]
    def run(self,fn,done):
        if self.busy:return
        self.busy=True; self.status.set('Working…'); future=self.pool.submit(fn)
        def poll():
            if not future.done(): self.after(50,poll); return
            self.busy=False
            try:done(future.result())
            except Exception as e:self.loaded=False; self.hw.set('Transaction failed — reconnect'); self.status.set(str(e)+'; reconnect before retrying')
        self.after(50,poll)
    def connect(self):
        if self.busy:return
        port=self.port.get(); self.loaded=False
        def work():
            import serial
            if self.board:self.board.serial.close(); self.board=None
            s=serial.Serial(port,115200,timeout=2,write_timeout=2)
            try:b=BearingAxiBoard(s); b.ping(); return b
            except Exception:s.close(); raise
        def done(b):self.board=b; self.hw.set('Connected • model not programmed'); self.status.set('Board connected; program model')
        self.run(work,done)
    def program_model(self):
        if self.busy:return
        if not self.board or not self.model:return self.status.set('Connect and load model first')
        self.loaded=False
        def done(_):self.loaded=True; self.hw.set('Model programmed'); self.status.set('Model programmed')
        self.run(lambda:program(self.board,self.model),done)
    def preview(self):
        if not self.model:return self.status.set('Load model first')
        self.guarded(self._preview)
    def _preview(self):
        values=self.values(); q,logits,pred=reference_prediction(values,self.model); self.winner=pred; result=f'Python logits {logits}; class {pred}'; self.result.set(result); self.history.append((self.mode.get(),values,result))
    def infer(self):
        if not self.loaded:return self.status.set('Program model first')
        def start():
            self.pause(); values=self.values(); source=self.mode.get(); self.run(lambda:compare(self.board,values,self.model),lambda r:self.show_result(source,values,r))
        self.guarded(start)
    def show_result(self,source,values,r):
        self.winner=r['class']; self.result.set(f"Python {r['reference']} / FPGA {r['fpga']} / class {r['class']} / {r['cycles']} cycles / match {r['match']}"); self.history.append((source,values,r))
    def close(self):
        if self.busy:return self.status.set('Wait for current transaction')
        if self.board:self.board.serial.close()
        self.pool.shutdown(); self.destroy()

if __name__=='__main__': Monitor().mainloop()

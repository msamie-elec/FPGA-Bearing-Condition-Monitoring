"""Qt desktop candidate. Existing numerical and transport modules remain authoritative."""
import time, sys, webbrowser, math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W, QtSvgWidgets as S
from PySide6 import QtSvg
import pyqtgraph as pg
from .analysis import analyze_simulation
from .simulator import BearingConfig, CONDITIONS
from .measured import read_recording, replay_window
from .advanced_features import NAMES, extract
from .model_io import read_model, reference_prediction, measurement_to_int8
from .nn_inspector import trace
from .axi_application import program, compare
from host.bearing_axi_serial import BearingAxiBoard, verify_firmware
from .plot_export import export_plots
ROOT=Path(__file__).resolve().parent
IP='https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator'
DATA='https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download'
BLUE='#286ca8'; GREEN='#168367'; ORANGE='#c77927'; INK='#17354d'

def button(text,fn,layout):
    b=W.QPushButton(text); b.clicked.connect(fn); layout.addWidget(b); return b

def group(title,layout):
    g=W.QGroupBox(title); l=W.QVBoxLayout(g); layout.addWidget(g); return l

def scroll(widget):
    s=W.QScrollArea(); s.setWidgetResizable(True); widget.layout().setSizeConstraint(W.QLayout.SizeConstraint.SetMinimumSize); s.setWidget(widget); s.setFrameShape(W.QFrame.Shape.NoFrame); return s

class HitLine(W.QGraphicsLineItem):
    def boundingRect(self):
        return super().boundingRect().adjusted(-6,-6,6,6)
    def shape(self):
        path=G.QPainterPath(); path.moveTo(self.line().p1()); path.lineTo(self.line().p2())
        stroker=G.QPainterPathStroker(); stroker.setWidth(12); return stroker.createStroke(path)

class FitView(W.QGraphicsView):
    def fit(self):
        if not self.sceneRect().isEmpty(): self.fitInView(self.sceneRect(), C.Qt.AspectRatioMode.KeepAspectRatio)
    def resizeEvent(self,e):
        super().resizeEvent(e); self.fit()

class VectorImage(W.QWidget):
    def __init__(self,path,height):
        super().__init__(); self.renderer=QtSvg.QSvgRenderer(str(path)); self.setFixedHeight(height)
        self.renderer.setAspectRatioMode(C.Qt.AspectRatioMode.KeepAspectRatio)
    def paintEvent(self,e):
        p=G.QPainter(self); self.renderer.render(p,C.QRectF(self.rect()))

class Monitor(W.QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('Bearing condition monitor | FBCM_32 / firmware 20'); screen=W.QApplication.primaryScreen().availableGeometry(); self.resize(min(1500,screen.width()-20),min(850,screen.height()-65)); self.setMinimumSize(760,480)
        self.setWindowIcon(G.QIcon(str(ROOT/'help_assets/app_icon.ico')))
        self.board=None; self.firmware=None; self.loaded=False; self.last_ok=0; self.model=None; self.record=None; self.analysis=None; self.frame=0; self.pairs=[]; self.features=[]; self.values=[]; self.trace=None; self.selected=None; self.busy=False; self.playing=False; self.pool=ThreadPoolExecutor(1); self.future=None; self.start_time=time.monotonic()
        base=W.QWidget(); self.setCentralWidget(base); outer=W.QVBoxLayout(base); outer.setContentsMargins(12,10,12,8)
        head=W.QHBoxLayout(); outer.addLayout(head); title=W.QLabel('BEARING CONDITION MONITOR'); title.setObjectName('heading'); head.addWidget(title,1); button('Neural IP · GitHub',lambda:webbrowser.open(IP),head); button('Engineering guide',self.help,head)
        sub=W.QLabel('Reusable INT8 neural accelerator  /  Python reference ↔ Artix-7 hardware'); outer.addWidget(sub)
        split=W.QSplitter(); outer.addWidget(split,1)
        left=W.QWidget(); ll=W.QVBoxLayout(left); ll.setContentsMargins(4,4,4,4); split.addWidget(scroll(left)); l=group('01  Operating conditions',ll)
        self.source=W.QComboBox(); self.source.addItems(['Virtual','Experimental data','Manual']); l.addWidget(self.source); self.condition=W.QComboBox(); self.condition.addItems(CONDITIONS); l.addWidget(self.condition)
        self.rig=VectorImage(ROOT/'qt_assets/rig.svg',80); l.addWidget(self.rig); self.condition.currentTextChanged.connect(self.update_rig)
        self.params={}; self.sliders=[]; self.pending=[]; self.source_dirty=False; self.last_context={}; self.quant=[]
        for name,lo,hi,step,val in [('rpm',600,3600,50,1500),('load',.1,2,.05,1),('severity',0,1,.05,.5),('noise',0,1,.01,.05)]:
            row=W.QHBoxLayout(); row.addWidget(W.QLabel(name.upper())); spin=W.QDoubleSpinBox(); spin.setRange(lo,hi); spin.setSingleStep(step); spin.setDecimals(0 if name=='rpm' else 2); spin.setValue(val); row.addWidget(spin); l.addLayout(row); self.params[name]=spin
            slider=W.QSlider(C.Qt.Orientation.Horizontal); slider.setRange(0,round((hi-lo)/step)); slider.setValue(round((val-lo)/step)); slider.valueChanged.connect(lambda n,s=spin,a=lo,d=step:s.setValue(a+n*d)); spin.valueChanged.connect(lambda v,s=slider,a=lo,d=step:s.setValue(round((v-a)/d))); l.addWidget(slider); self.sliders.append(slider)
        button('Open experimental MAT file',self.open_record,l); self.record_info=W.QLabel('No recording loaded'); self.record_info.setWordWrap(True); l.addWidget(self.record_info); l.addWidget(W.QLabel('Next window start sample')); self.offset=W.QSpinBox(); self.offset.setRange(0,10000000); self.offset.setSingleStep(8192); l.addWidget(self.offset)
        button('Dataset source',lambda:webbrowser.open(DATA),l); button('Export signals and scores',self.export,l); ll.addStretch()
        mid=W.QWidget(); ml=W.QVBoxLayout(mid); split.addWidget(mid); self.tabs=W.QTabWidget(); ml.addWidget(self.tabs,1)
        net=W.QWidget(); nl=W.QVBoxLayout(net); self.tabs.addTab(net,'02  Neural network'); opts=W.QHBoxLayout(); nl.addLayout(opts); self.activity=W.QCheckBox('Activity'); self.activity.setChecked(True); self.weights=W.QCheckBox('Weights'); opts.addWidget(self.activity); opts.addWidget(self.weights); opts.addStretch(); self.activity.toggled.connect(self.draw_network); self.weights.toggled.connect(self.draw_network)
        self.scene=W.QGraphicsScene(); self.view=FitView(self.scene); self.view.setRenderHint(G.QPainter.RenderHint.Antialiasing); nl.addWidget(self.view,1); self.topology=W.QLabel('Load a model'); nl.addWidget(self.topology); hint=W.QLabel('Select a neuron or connection to inspect host arithmetic and loaded weights.'); hint.setWordWrap(True); nl.addWidget(hint); self.detail=W.QPlainTextEdit(); self.detail.setReadOnly(True); self.detail.setFixedHeight(78); nl.addWidget(self.detail); self.scene.selectionChanged.connect(self.inspect)
        signals=W.QWidget(); sl=W.QVBoxLayout(signals); self.tabs.addTab(signals,'Signals / FFT'); tools=W.QHBoxLayout(); sl.addLayout(tools); tools.addWidget(W.QLabel('FFT range')); self.fft=W.QComboBox(); self.fft.addItems(['Full','500','2000','10000']); tools.addWidget(self.fft); self.log=W.QCheckBox('dB magnitude'); tools.addWidget(self.log); tools.addStretch(); self.fft.currentIndexChanged.connect(self.draw_plots); self.log.toggled.connect(self.draw_plots)
        self.plots=[]; self.curves=[]
        for name,unit,col in [('Vibration','s',BLUE),('Motor current','s',GREEN),('Vibration spectrum','Hz',BLUE),('Current spectrum','Hz',GREEN)]:
            p=self.plot(name,unit); sl.addWidget(p,1); self.plots.append(p); self.curves.append(p.plot(pen=pg.mkPen(col,width=1.5)))
        self.provenance=W.QLabel('Virtual signals'); self.provenance.setWordWrap(True); sl.addWidget(self.provenance)
        manual=W.QWidget(); self.form=W.QFormLayout(manual); self.tabs.addTab(scroll(manual),'Features / manual'); self.manual=[]
        right=W.QWidget(); rl=W.QVBoxLayout(right); split.addWidget(scroll(right)); r=group('03  FPGA setup',rl); board=VectorImage(ROOT/'qt_assets/board.svg',72); r.addWidget(board)
        self.leds=[W.QLabel() for _ in range(3)]; [r.addWidget(x) for x in self.leds]; r.addWidget(W.QLabel('Configure FBCM_20 in Vivado first.')); self.port=W.QLineEdit('COM4'); r.addWidget(self.port); self.connect_btn=button('Connect FPGA',self.connect,r); self.load_btn=button('Load model',self.open_model,r); self.program_btn=button('Program model',self.program,r)
        r=group('04  Monitoring',rl); self.engine=W.QComboBox(); self.engine.addItems(['Python only','Python + FPGA']); r.addWidget(self.engine); self.run_btn=button('Run',self.run,r); actions=W.QHBoxLayout(); r.addLayout(actions); button('Pause',self.pause,actions); self.step_btn=button('Step',lambda:self.step(),actions); self.reset_btn=button('Reset',self.reset,actions)
        self.sim=W.QLabel('SIM  —'); self.imp=W.QLabel('IMP  —'); self.match=W.QLabel('Awaiting inference'); self.sim.setObjectName('sim'); self.imp.setObjectName('imp'); [r.addWidget(x) for x in (self.sim,self.imp,self.match)]
        self.score=self.plot('Score margin history','window'); self.score.setMinimumHeight(90); self.score.addLegend(); self.sc=self.score.plot(name='Python',pen=pg.mkPen(BLUE,width=2)); self.ic=self.score.plot(name='FPGA',pen=pg.mkPen(ORANGE,width=2,style=C.Qt.PenStyle.DashLine)); self.score.setParent(self); self.score.hide(); rl.addStretch(); split.setSizes([220,900,245]); split.setStretchFactor(0,0); split.setStretchFactor(1,1); split.setStretchFactor(2,0); split.setCollapsible(0,False); split.setCollapsible(2,False)
        self.status=W.QLabel('Load a model to begin'); self.dot=W.QLabel('●'); self.statusBar().addWidget(self.dot); self.statusBar().addWidget(self.status,1); self.state=W.QLabel('Idle'); self.statusBar().addPermanentWidget(self.state)
        self.timer=C.QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(100); self.source.currentTextChanged.connect(self.source_changed); self.engine.currentIndexChanged.connect(self.pause); self.set_features(NAMES[:8]); self.source_changed(); self.refresh()
    def plot(self,name,unit):
        p=pg.PlotWidget(background='white'); p.setTitle(name,color=INK,size='12pt'); p.setLabel('bottom',unit); p.showGrid(x=True,y=True,alpha=.15); p.setMinimumHeight(65)
        for side in ('left','bottom'):
            a=p.getAxis(side); a.setTickFont(G.QFont('Segoe UI',10)); a.setTextPen(INK)
        return p
    def error(self,e): self.pause(); self.status.setText(str(e)); W.QMessageBox.warning(self,'Monitor',str(e))
    def update_rig(self,*_):
        mode=self.source.currentText(); fault=self.condition.currentText() if mode=='Virtual' else 'healthy'
        self.rig.renderer.load(str(ROOT/f'qt_assets/rig_{fault}.svg')); self.rig.renderer.setAspectRatioMode(C.Qt.AspectRatioMode.KeepAspectRatio); self.rig.update()
    def after_transaction(self,fn):
        self.pause()
        if self.busy: self.pending.append(fn); self.status.setText('Waiting for current transaction…')
        else: fn()
    def source_changed(self,*_):
        self.pause(); self.update_rig()
        if self.busy:
            if not self.source_dirty: self.source_dirty=True; self.pending.append(self.apply_source)
        else: self.apply_source()
    def apply_source(self):
        self.source_dirty=False; mode=self.source.currentText(); manual=mode=='Manual'; virtual=mode=='Virtual'
        self.condition.setEnabled(virtual)
        for x in [*self.params.values(),*self.sliders]: x.setEnabled(virtual)
        for x, label in zip(self.manual,self.float_labels):
            x.setVisible(manual); label.setVisible(not manual)
        self.offset.setEnabled(mode=='Experimental data'); self.reset(); self.analysis=None; self.draw_plots()
        for q in self.quant: q.setText('—')
        self.feature_note.setText('Editable hypothetical features; bypass signal extraction.' if manual else 'Read-only extracted features; INT8 column shows actual encoded NN inputs after inference.')
        if manual:self.tabs.setCurrentIndex(2)
    def set_features(self,names):
        while self.form.rowCount(): self.form.removeRow(0)
        self.features=list(names); self.manual=[]; self.quant=[]; self.float_labels=[]
        self.feature_note=W.QLabel(); self.feature_note.setWordWrap(True); self.form.addRow(self.feature_note)
        self.form.addRow('Feature',W.QLabel('Floating point value / signed INT8'))
        for n in names:
            x=W.QDoubleSpinBox(); x.setRange(-1e12,1e12); x.setDecimals(8); x.setSingleStep(.01); x.setMaximumWidth(230)
            label=W.QLabel('—'); label.setMinimumWidth(180); label.setStyleSheet('background:white; padding:6px; color:#17354d'); label.setTextInteractionFlags(C.Qt.TextInteractionFlag.TextSelectableByMouse)
            q=W.QLabel('—'); q.setMinimumWidth(65); row=W.QHBoxLayout(); row.addWidget(x); row.addWidget(label); row.addWidget(q); row.addStretch(); self.form.addRow(n.replace('_',' '),row); self.manual.append(x); self.quant.append(q); self.float_labels.append(label)
        self.source_changed()
    def open_record(self):
        self.after_transaction(self.choose_record)
    def choose_record(self):
        p,_=W.QFileDialog.getOpenFileName(self,'Open local Paderborn experimental recording','','MAT (*.mat)')
        if p:
            try:
                self.record=read_recording(Path(p),ROOT/'paderborn_labels_official.csv'); m=self.record.provenance
                self.record_info.setText(f"{m['source_file']}\nBearing {m['bearing_id']} · {'Damaged' if m['ground_truth'] else 'Healthy'}\nOperating code: {m['operating_condition']}\n{m['samples']:,} samples · {m['effective_sample_rate_hz']:.1f} Hz")
                self.source.setCurrentText('Experimental data'); self.apply_source(); self.offset.setValue(0); self.status.setText(Path(p).name)
            except Exception as e:self.error(e)
    def open_model(self):
        if self.busy:return
        self.pause(); p,_=W.QFileDialog.getOpenFileName(self,'Load model',str(ROOT.parent/'build/bearing/topology_search'),'JSON (*.json)')
        if p:
            try:self.selected=None; self.detail.clear(); self.model=read_model(p); self.loaded=False; self.set_features(self.model['feature_names']); self.reset(); self.status.setText('Model: '+str(self.model.get('model_status','unknown'))); self.draw_network()
            except Exception as e:self.error(e)
    def submit(self,fn,done):
        if self.busy:return
        self.busy=True; self.future=self.pool.submit(fn); self.done=done; self.refresh()
    def connect(self):
        self.pause(); port=self.port.text(); self.loaded=False; self.firmware=None; self.last_ok=0
        def work():
            import serial
            if self.board:self.board.serial.close()
            s=serial.Serial(port,115200,timeout=2,write_timeout=2)
            try:b=BearingAxiBoard(s); return b,verify_firmware(b)
            except Exception:s.close(); raise
        def done(r):self.board,self.firmware=r; self.last_ok=time.monotonic(); self.status.setText(f'Firmware 0x{self.firmware:08X} verified')
        self.submit(work,done)
    def program(self):
        self.pause()
        if not self.firmware or not self.model:return self.status.setText('Connect and load model first')
        self.loaded=False
        def done(_):self.loaded=True; self.last_ok=time.monotonic(); self.status.setText('Model load acknowledged')
        self.submit(lambda:program(self.board,self.model),done)
    def run(self):
        if self.ready():self.playing=True
    def ready(self):
        if not self.model:self.status.setText('Load model first'); return False
        if self.engine.currentIndex()==1 and not self.loaded:self.status.setText('Connect and program FPGA first'); return False
        return not self.busy
    def pause(self,*_):self.playing=False
    def reset(self):
        self.pause()
        if self.busy:return
        self.frame=0; self.offset.setValue(0); self.pairs=[]; self.values=[]; self.trace=None; self.analysis=None; self.last_context={}; self.draw_plots(); [q.setText('—') for q in self.quant]; self.start_time=time.monotonic(); self.sim.setText('SIM  —'); self.imp.setText('IMP  —'); self.match.setText('Awaiting inference'); self.sc.clear(); self.ic.clear(); self.draw_network(); self.status.setText('History cleared')
    def step(self, scheduled=False):
        if (self.playing and not scheduled) or not self.ready():return
        try:
            mode=self.source.currentText()
            if mode=='Manual': a=None; v=[x.value() for x in self.manual]
            else:
                if mode=='Virtual':a=analyze_simulation(BearingConfig(condition=self.condition.currentText(),duration=.128,diameter_ratio=.2324,seed=42+self.frame,**{k:x.value() for k,x in self.params.items()}))
                else:
                    if self.record is None:raise ValueError('Open a recording first')
                    a=replay_window(self.record,self.offset.value())
                bank=dict(zip(NAMES,extract(a.vibration,a.current,a.sample_rate_hz))); v=[float(bank[n]) for n in self.features]; [x.setValue(y) for x,y in zip(self.manual,v)]
            self.analysis=a; encoded=measurement_to_int8(v,self.model); self.last_context={'mode':mode,'model_status':self.model.get('model_status'),'topology':[self.model['input_size'],*self.model['layer_sizes']],'operating_parameters':{k:x.value() for k,x in self.params.items()} if mode=='Virtual' else {},'recording':a.provenance if a else None,'int8_inputs':[int(x) for x in encoded]}; self.draw_plots(); self.provenance.setText(f"{a.provenance.get('kind')} · {a.provenance.get('source_file',a.provenance.get('source','virtual'))} · units: {a.provenance.get('units','unverified')}" if a else 'Manual hypothetical features')
            def finish(r):
                [q.setText(str(int(x))) for q,x in zip(self.quant,encoded)]; [label.setText(format(value,".9g")) for label,value in zip(self.float_labels,v)]; self.values.append(v); self.trace=trace(v,self.model); self.pairs.append(dict(r,elapsed=time.monotonic()-self.start_time)); self.frame+=1
                if mode=='Experimental data':
                    next_offset=self.offset.value()+8192
                    if next_offset+8192>int((self.record.time[-1]-self.record.time[0])*64000)+1: self.pause()
                    self.offset.setValue(next_offset)
                self.update_result()
            if self.engine.currentIndex()==0:
                _,scores,pred=reference_prediction(v,self.model); finish(dict(reference=list(scores),reference_class=pred,fpga=None,cycles=None,match=None))
            else:
                def work():
                    if not self.board.read(4)&8:raise RuntimeError('FPGA model not ready')
                    return compare(self.board,v,self.model)
                def done(r):self.last_ok=time.monotonic(); finish(r)
                self.submit(work,done)
        except Exception as e:self.error(e)
    def tick(self):
        if self.future is not None and self.future.done():
            f=self.future; self.future=None; self.busy=False
            try:self.done(f.result())
            except Exception as e:self.loaded=False; self.firmware=None; self.last_ok=0; self.error(e)
        if not self.busy and self.pending:
            pending,self.pending=self.pending,[]
            for fn in pending: fn()
        if self.playing and not self.busy:
            self.step(scheduled=True)
        self.refresh()
    def refresh(self):
        for label,ok,t in zip(self.leds,[self.firmware is not None,self.loaded,time.monotonic()-self.last_ok<3],['Firmware identified','Model load acknowledged','Recent valid UART']):label.setText(('●  ' if ok else '○  ')+t); label.setStyleSheet('color:'+ (GREEN if ok else '#687d8e'))
        self.dot.setStyleSheet('color:'+ (ORANGE if self.busy else GREEN if self.playing else '#8293a0')); self.state.setText('Processing' if self.busy else 'Monitoring' if self.playing else 'Paused / idle')
        for b in (self.connect_btn,self.load_btn,self.program_btn,self.run_btn,self.step_btn,self.reset_btn):b.setEnabled(not self.busy)
        self.source.setEnabled(True); self.engine.setEnabled(not self.busy); self.offset.setEnabled(not self.busy and self.source.currentText()=='Experimental data')
    def update_result(self):
        r=self.pairs[-1]; names=['Healthy','Damaged']; self.sim.setText(f"SIM  {names[r['reference_class']]}  {r['reference']}"); self.imp.setText('IMP  —' if r['fpga'] is None else f"IMP  {names[r['class']]}  {r['fpga']}"); self.match.setText('Software reference only' if r['fpga'] is None else f"{'Exact match' if r['match'] else 'Mismatch'} · {r['cycles']} cycles")
        rows=self.pairs[-100:]; x=np.arange(len(self.pairs)-len(rows)+1,len(self.pairs)+1); self.sc.setData(x,[p['reference'][1]-p['reference'][0] for p in rows]); self.ic.setData(x,[np.nan if p['fpga'] is None else p['fpga'][1]-p['fpga'][0] for p in rows]); self.status.setText(f"{len(self.pairs)} windows · {sum(p['fpga'] is not None for p in self.pairs)} compared · {sum(p['match'] is False for p in self.pairs)} mismatches"); self.draw_network()
    def draw_plots(self,*_):
        a=self.analysis
        if a is None:
            for c in self.curves:c.clear()
            return
        for j,(x,y) in enumerate([(a.time,a.vibration),(a.time,a.current),(a.frequency_hz,a.vibration_amplitude),(a.frequency_hz,a.current_amplitude)]):
            if j>=2:
                if self.fft.currentText()!='Full':k=x<=float(self.fft.currentText()); x=x[k]; y=y[k]
                if self.log.isChecked():y=20*np.log10(np.maximum(y,1e-12))
                self.plots[j].setLabel('left','dB re 1 unit' if self.log.isChecked() else 'Amplitude')
            self.curves[j].setData(x,y)
    def draw_network(self,*_):
        self.scene.clear()
        if not self.model:return
        dims=[self.model['input_size'],*self.model['layer_sizes']]; height=max(460,max(dims)*42); width=max(940,460+len(dims)*100); self.scene.setSceneRect(0,0,width,height+45); coords=[]
        for l,n in enumerate(dims):coords.append([(290+l*(width-570)/(len(dims)-1),45+(i+.5)*(height-45)/n) for i in range(n)])
        for l,(a,b) in enumerate(zip(coords,coords[1:])):
            for j,(x,y) in enumerate(b):
                for i,(u,v) in enumerate(a):
                    w=self.model['weights'][l][j][i]; item=HitLine(u,v,x,y); item.setPen(G.QPen(G.QColor('#a8b9c8' if not self.weights.isChecked() else BLUE if w>=0 else ORANGE),.7)); self.scene.addItem(item); item.setFlag(W.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable); item.setData(0,('weight',l,j,i)); item.setToolTip(f'Weight {w}')
        for l,layer in enumerate(coords):
            for i,(x,y) in enumerate(layer):
                value=self.trace[0][l][i] if self.trace else None; color=BLUE if l==0 else GREEN if self.activity.isChecked() and value is not None and value>0 else '#a4b6c7'; item=self.scene.addEllipse(x-8,y-8,16,16,G.QPen(G.QColor('white')),G.QBrush(G.QColor(color))); item.setFlag(W.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable); item.setData(0,('node',l,i)); item.setToolTip(f'Host activation: {value}')
                if l==0 or l==len(dims)-1:
                    t=self.scene.addText(self.features[i].replace('_',' ') if l==0 else ['Healthy','Damaged'][i],G.QFont('Segoe UI',12)); t.setPos(4 if l==0 else x+10,y-19)
        self.topology.setText(' → '.join(map(str,dims))+'   |   INT8 weights · INT32 biases'); self.view.setSceneRect(self.scene.sceneRect()); self.draw_histories(height,width,coords); self.view.fit(); self.show_selection()
    def spark(self,values,x,y,w,h,color):
        vals=np.asarray(values,dtype=float); finite=np.isfinite(vals)
        if not finite.any():return
        lo,hi=vals[finite].min(),vals[finite].max(); path=G.QPainterPath(); started=False
        for j,v in enumerate(vals):
            if not np.isfinite(v):started=False; continue
            px=x+w*j/max(1,len(vals)-1); py=y+h*(.5 if hi==lo else 1-(v-lo)/(hi-lo))
            if started:path.lineTo(px,py)
            else:path.moveTo(px,py); started=True
        self.scene.addPath(path,G.QPen(G.QColor(color),1.5))
    def draw_histories(self,height,width,coords):
        for i,(_,y) in enumerate(coords[0]):
            self.spark([v[i] for v in self.values[-100:]],5,y+3,250,max(9,min(32,height/len(coords[0])-22)),BLUE if self.features[i].startswith('vibration') else GREEN)
        for k,(key,label,col) in enumerate([('reference','SIM / Python',BLUE),('fpga','IMP / FPGA',ORANGE)]):
            x=width-185; y=35+k*height/2; h=height/2-20
            self.scene.addRect(x,y,180,h,G.QPen(G.QColor(col)),G.QBrush(G.QColor('#f5f8fb')))
            t=self.scene.addText(label,G.QFont('Segoe UI',12)); t.setDefaultTextColor(G.QColor(col)); t.setPos(x+8,y+4)
            rows=self.pairs[-100:]; last=rows[-1].get(key) if rows else None
            t=self.scene.addText(str(last) if last is not None else 'Awaiting result'); t.setPos(x+8,y+28)
            self.spark([p[key][1]-p[key][0] if p.get(key) is not None else np.nan for p in rows],x+8,y+60,164,max(10,h-80),col)
    def inspect(self):
        items=self.scene.selectedItems()
        if items and items[0].data(0):self.selected=items[0].data(0); self.show_selection()
    def show_selection(self):
        d=self.selected
        for item in self.scene.items():
            key=item.data(0)
            if not key: continue
            active=key==d or (d and d[0]=='weight' and key[0]=='node' and key in [('node',d[1],d[3]),('node',d[1]+1,d[2])])
            if isinstance(item,HitLine):
                _,l,j,i=key; w=self.model['weights'][l][j][i]; item.setPen(G.QPen(G.QColor('#8a28aa' if active else '#a8b9c8' if not self.weights.isChecked() else BLUE if w>=0 else ORANGE),3 if active else .7)); item.setZValue(1 if active else 0)
            elif isinstance(item,W.QGraphicsEllipseItem): item.setPen(G.QPen(G.QColor('#8a28aa' if active else 'white'),3 if active else 1)); item.setZValue(2)
        if not d or not self.model:return
        try:
            if d[0]=='weight':
                _,l,j,i=d; w=self.model['weights'][l][j][i]; msg=f'Layer {l+1}, neuron {j}, input {i} | INT8 weight: {w}'
                if self.trace:msg+=f' | Input: {self.trace[0][l][i]} | Product: {self.trace[1][l][j]["products"][i]}'
            else:
                _,l,i=d; msg=f'Layer {l}, neuron {i}'
                if self.trace:
                    msg+=f' | Host activation: {self.trace[0][l][i]}'
                    if l:
                        r=self.trace[1][l-1][i]; msg+=f'\nBias: {r["bias"]} | Accumulator: {r["accumulator"]} | Shifted: {r["shifted"]} | Clipped: {r["clipped"]}'
            self.detail.setPlainText(msg+'\nHost arithmetic; not FPGA internal readback.')
        except IndexError:self.selected=None; self.detail.clear()
    def export(self):
        self.after_transaction(self.export_snapshot)
    def export_snapshot(self):
        if not self.pairs: self.status.setText('Run at least one window before exporting'); return
        p,_=W.QFileDialog.getSaveFileName(self,'Export plots','bearing_monitor_plots.zip','ZIP (*.zip)')
        if p:
            try:export_plots(p,self.analysis,self.values,self.pairs,self.features,self.last_context); self.status.setText('Exported '+p)
            except Exception as e:self.error(e)
    def help(self):
        from .qt_guide import Guide
        self.guide=Guide(self); self.guide.show()
    def closeEvent(self,e):
        if self.busy:e.ignore(); self.status.setText('Wait for current transaction'); return
        self.timer.stop(); self.pool.shutdown();
        if self.board:self.board.serial.close()
        e.accept()

def main():
    app=W.QApplication(sys.argv); app.setFont(G.QFont('Segoe UI',9)); app.setStyle('Fusion'); app.setStyleSheet('''QWidget{color:#17354d} QMainWindow{background:#edf2f6} QGroupBox{font-weight:600;border:1px solid #c4d2df;border-radius:6px;margin-top:10px;padding-top:5px} QGroupBox::title{subcontrol-origin:margin;left:9px} QPushButton,QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit{min-height:20px;padding:1px 5px} QCheckBox::indicator{width:20px;height:20px} QComboBox::drop-down{width:28px} QSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::up-button,QDoubleSpinBox::down-button{width:26px} QTabBar::tab{padding:5px 8px} QLabel#heading{font-size:19px;font-weight:700} QLabel#sim{color:#286ca8;font-weight:600} QLabel#imp{color:#c77927;font-weight:600}'''); win=Monitor(); win.show(); sys.exit(app.exec())
if __name__=='__main__':main()

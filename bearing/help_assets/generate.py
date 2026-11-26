"""Regenerate exact, editable engineering figures with Python + Pillow (authoring only)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
OUT=Path(__file__).parent
W=1000
NAVY='#17354d'; INK='#24384a'; MUTED='#52677b'; BLUE='#e5edf8'; GREEN='#e3efe4'; AMBER='#f8edd4'; PURPLE='#ebe5f5'; WHITE='#ffffff'
FONT='DejaVuSans.ttf'; BOLD='DejaVuSans-Bold.ttf'
def font(n,b=False): return ImageFont.truetype(BOLD if b else FONT,n)
def start(title,sub,h):
 global im,d
 im=Image.new('RGB',(W,h),'#f7f9fb');d=ImageDraw.Draw(im);d.rectangle((0,0,W,100),fill=NAVY);d.text((32,20),title,font=font(30,True),fill=WHITE);d.text((32,61),sub,font=font(18),fill='#d5e4ef')
def center(x,y,s,n=23,b=False,color=INK): d.text((x,y),s,font=font(n,b),fill=color,anchor='mm')
def box(x,y,w,h,t,s='',c=BLUE):
 d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill=c,outline='#aab9c8',width=2);center(x+w/2,y+h/2-(13 if s else 0),t,23,True); 
 if s:center(x+w/2,y+h/2+19,s,18)
def arrow(x,y,z):
 d.line((x,y,x,z-8),fill=MUTED,width=3);d.polygon([(x-7,z-10),(x+7,z-10),(x,z)],fill=MUTED)
def flow(items,y=125):
 for i,(t,s,c) in enumerate(items):
  box(85,y,830,76,t,s,c)
  if i<len(items)-1:arrow(500,y+76,y+102)
  y+=102
def save(n):im.save(OUT/(n+'.png'))
start('System architecture','FBCM_5 • software and hardware boundary',790)
box(45,125,440,76,'Virtual bearing','Synthetic signals',GREEN);box(515,125,440,76,'Measured recordings','Paderborn MAT replay',GREEN)
for x in (265,735):arrow(x,201,225)
flow([('Laptop signal processing','8 / 16 / 24 features • scaling • INT8',GREEN),('Dashboard and Python reference','Model-dependent topology and signed logits',GREEN),('USB UART • 115200 baud','Host driver and serial protocol',BLUE),('Arty A7 • UART → AXI → NPU','Runtime topology wrapper; RTL regression passed',BLUE),('Inference comparison','Physical board validation pending',AMBER)],225);save('overview')
start('Bearing anatomy and fault mechanisms','Illustrative cross-section • not a photograph of the source rig',570)
cx,cy=275,320
for r,c in [(175,'#8c9ba9'),(153,'#34495b'),(123,'#c2ced7'),(95,'#34495b'),(70,'#aab8c4'),(45,'#52677b')]:d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=c,outline=INK,width=2)
for i in range(8):
 a=i*math.pi/4;x=cx+123*math.cos(a);y=cy+123*math.sin(a);d.ellipse((x-24,y-24,x+24,y+24),fill='#edf2f6',outline=INK,width=2)
for y,t,s in [(145,'BPFO • outer race','Repeated outer-race impacts'),(235,'BPFI • inner race','Shaft-modulated impacts'),(325,'BSF • rolling element','Ball spin defect'),(415,'FTF • cage','Cage rotation signature')]:box(500,y,455,75,t,s)
center(275,530,'Outer / inner races • balls • cage',19);save('mechanical')
start('Virtual bearing model','Ideal geometry and illustrative signal synthesis',650)
flow([('Operating controls','RPM • load • severity • noise',BLUE),('Characteristic frequencies','BPFO / BPFI / BSF / FTF',BLUE),('Signal synthesis','Damped impacts + modulation + seeded noise',PURPLE),('Vibration and motor current','Arbitrary units; not calibrated to measured rig',AMBER),('Feature extraction','Same definitions as measured replay',GREEN)]);save('simulation')
start('Experimental measurement pipeline','Paderborn University • schematic, not exact instrumentation',650)
flow([('Motor and test bearing','Healthy and damaged physical specimens',BLUE),('Recorded vibration + motor current','Multiple operating conditions • MAT files',GREEN),('Local dataset audit','30 bearings • 2,399 readable recordings',GREEN),('Window extraction','74,374 correlated windows • one file excluded',GREEN),('Bearing-ID partition','22 development bearings / 8 reserved',PURPLE)]);save('measurement')
start('Training and deployment','Exported model is the software / hardware contract',750)
flow([('Measured feature bank','Time, spectrum and envelope • 8 / 16 / 24',GREEN),('Grouped development validation','Topology / solver / balancing search',PURPLE),('Training-only calibration','Robust scaling → signed INT8',PURPLE),('Export model','Topology • weights • INT32 biases • shift',PURPLE),('Python integer reference','24–16–8–2 candidate: 528 weights / 26 biases',GREEN),('FPGA deployment','Runtime topology regression passed',AMBER)]);save('training')
start('Diagnostic assessment','FBCM_4 development folds • not reserved-test accuracy',510)
for i,(n,mean,lo,hi) in enumerate([(8,73.90,51.79,92.14),(16,78.27,49.11,94.07),(24,80.03,50.24,95.73)]):
 y=150+i*95;d.text((35,y),f'{n} features',font=font(22,True),fill=INK);d.rounded_rectangle((235,y,900,y+30),radius=8,fill='#e1e6eb');d.rounded_rectangle((235,y,235+665*mean/100,y+30),radius=8,fill='#6485b1');d.text((910,y),f'{mean:.1f}%',font=font(18,True),fill=INK);d.text((235,y+38),f'Fold range {lo:.2f}% – {hi:.2f}%',font=font(18),fill=MUTED)
box(35,440,930,48,'Experimental quality • weak worst-fold generalisation',c=AMBER);save('assessment')
start('FPGA architecture','Arty A7-35T • 100 MHz target • protected accelerator core',750)
flow([('UART RX / TX','Serial synchronisation and packet processing',GREEN),('UART-to-AXI bridge','Checksum, timeout and transaction control',GREEN),('AXI4-Lite / AXI4-Stream','Control and model loading / inference data',GREEN),('Application wrapper v2','Variable topology; RTL regression passed',AMBER),('Reusable NPU','8 shared INT8 multiply lanes • INT32 accumulation',GREEN),('Output processing','Shift • saturation • ReLU • argmax',GREEN)]);save('fpga')
start('Verification and physical setup','Prior regression evidence is not physical board validation',750)
flow([('Python regression','33 / 33 passed in FBCM_5',GREEN),('AXI inference regression','4,096 / 4,096 • four model configurations',GREEN),('Imported IP integrity','9 / 9 • UART top-level smoke test passed',GREEN),('Serial end-to-end regression','64 / 64 vectors passed; four models',BLUE),('Vivado implementation','Check timing, DRC and utilisation',AMBER),('Arty A7 hardware comparison','Program compatible model • compare signed logits',AMBER)]);save('verification')

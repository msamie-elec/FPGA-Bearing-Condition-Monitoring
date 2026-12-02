"""Generate original, high-resolution vector diagrams for the engineering guide.

All graphics are schematic; never confuse illustrations with measured FPGA waveforms.
Run: python -m bearing.help_assets.generate_hires
Requires matplotlib only for regeneration; exported PNGs work without matplotlib.
"""
from pathlib import Path
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

OUT=Path(__file__).resolve().parent/'hires'
OUT.mkdir(parents=True,exist_ok=True)
BLUE='#2F6FB0'; GREEN='#238566'; ORANGE='#CE7F2F'; INK='#193248'; GREY='#7D8BA3'; PALE='#F1F5F9'; WHITE='#FFFFFF'; LINE='#A9BACC'; RED='#BC4D4C'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'svg.fonttype':'none'})

def start(title,subtitle=''):
    fig,ax=plt.subplots(figsize=(12,6.6),dpi=185)
    fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
    fig.patch.set_facecolor('white');ax.set_facecolor('white');ax.set_xlim(0,12);ax.set_ylim(0,6.6);ax.axis('off')
    ax.text(.38,6.23,title,ha='left',va='center',fontsize=23,fontweight='bold',color=INK)
    if subtitle:ax.text(.38,5.83,subtitle,ha='left',va='center',fontsize=12.5,color='#596E84')
    return fig,ax

def box(ax,x,y,w,h,title,sub='',color=BLUE,fs=17):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.025,rounding_size=.12',facecolor=WHITE,edgecolor=color,linewidth=1.6))
    ax.text(x+w/2,y+h*.62,title,ha='center',va='center',fontsize=fs,color=color,fontweight='bold')
    if sub:ax.text(x+w/2,y+h*.30,sub,ha='center',va='center',fontsize=12,color=INK)

def arrow(ax,x,y,X,Y,color=LINE,lw=2):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle='-|>',mutation_scale=16,linewidth=lw,color=color))

def note(ax,msg,y=.35):ax.text(.4,y,msg,fontsize=11.5,color='#61738A',ha='left',va='center')
def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=185,facecolor='white',bbox_inches=None)
    fig.savefig(OUT/(name+'.svg'),facecolor='white',bbox_inches=None)
    plt.close(fig)

# 1 signal chain
fig,ax=start('Deployment architecture','The classifier consumes feature vectors; the FPGA does not synthesise a vibration waveform')
box(ax,.35,3.95,2.26,1.06,'Signal sources','MAT replay or virtual input',BLUE,15)
box(ax,3.16,3.95,2.30,1.06,'Host feature bank','Vibration + motor current',BLUE,15)
box(ax,6.00,3.95,2.30,1.06,'INT8 encoder','8 / 16 / 24 inputs',BLUE,15)
box(ax,8.90,3.95,2.72,1.06,'Common input vector','Same quantised bytes',GREEN,15)
for a,b in [(2.62,3.12),(5.47,5.98),(8.31,8.88)]:arrow(ax,a,4.48,b,4.48)
arrow(ax,10.15,3.92,10.15,3.50);arrow(ax,10.15,3.47,3.80,3.47)
box(ax,2.02,2.10,3.42,1.04,'SIM / Python','Bit-exact integer reference',BLUE,16)
box(ax,6.74,2.10,3.50,1.04,'IMP / FPGA','UART → AXI → neural IP',ORANGE,16)
arrow(ax,3.8,3.46,3.8,3.17);arrow(ax,8.55,3.46,8.55,3.17)
arrow(ax,3.75,2.08,3.75,1.68);arrow(ax,8.57,2.08,8.57,1.68)
box(ax,3.43,.82,5.25,.77,'Two signed logits + class','Compare exact arithmetic and cycles',GREEN,16)
arrow(ax,3.75,1.65,5.0,1.59);arrow(ax,8.55,1.65,7.14,1.59);arrow(ax,6.08,1.57,6.08,1.60)
note(ax,'Electrical current and vibration are measured/generated on the host side, never predicted by this model.')
save(fig,'01_system_flow')

# 2 measured channels
fig,ax=start('What is measured and what is inferred?','Two source channels → eight scalar features per window → healthy/damaged prediction')
x=np.linspace(0,1,350); vib=.14*np.sin(2*np.pi*9*x)+.075*np.sin(2*np.pi*27*x);vib+=.65*np.exp(-((x-.25)/.011)**2)+.55*np.exp(-((x-.72)/.013)**2)
cur=.65*np.sin(2*np.pi*4*x)+.06*np.sin(2*np.pi*40*x)
for y,sig,col,name in [(4.15,vib,BLUE,'Vibration (single channel)'),(2.9,cur,GREEN,'Motor current (single channel)')]:
    ax.add_patch(FancyBboxPatch((.4,y-.10),4.45,1.08,boxstyle='round,pad=.025',facecolor='white',edgecolor=col,linewidth=1.5))
    ax.text(.62,y+.70,name,fontsize=13,color=col,fontweight='bold')
    pts=np.array(sig); pts=(pts-pts.min())/(pts.max()-pts.min())
    ax.plot(.62+x*3.95,y+.09+.40*pts,color=col,linewidth=1.75)
box(ax,5.47,3.45,2.28,1.48,'Feature extraction','4 vibration + 4 current',BLUE,15)
arrow(ax,4.85,4.4,5.42,4.15);arrow(ax,4.85,3.34,5.42,3.83)
box(ax,8.34,3.45,3.08,1.48,'Binary classifier','INT8 neural network',GREEN,15)
arrow(ax,7.77,4.19,8.29,4.19)
box(ax,7.97,1.55,3.82,.91,'Class 0 / Class 1','Healthy / Damaged scores',ORANGE,16)
arrow(ax,9.88,3.40,9.88,2.5)
note(ax,'Not a bearing-behaviour simulator, 3D vibration model, RUL predictor or validated diagnostic instrument.')
save(fig,'02_signals_and_scope')

#3 NN topology
fig,ax=start('Neural classifier — loaded 8–4–2 example','Actual number of nodes and weights follows the currently loaded model JSON')
names=['Vibration RMS','Vibration SD','Vibration crest','Vibration kurtosis','Current RMS','Current SD','Current crest','Current HF power']
yi=np.linspace(5.15,1.07,8); yh=np.linspace(4.63,1.60,4); yo=[4.15,2.07]
for i,y in enumerate(yi):
    ax.text(2.52,y,names[i],fontsize=12.8,ha='right',va='center',color=INK)
    ax.add_patch(Circle((2.86,y),.12,color=BLUE if i<4 else GREEN))
for j,y in enumerate(yh):ax.add_patch(Circle((6.30,y),.18,color=GREY))
for j,y in enumerate(yo):ax.add_patch(Circle((9.57,y),.22,color=GREEN if j==0 else ORANGE));ax.text(9.99,y,'Healthy' if j==0 else 'Damaged',fontsize=16,va='center',color=INK)
for y in yi:
 for yy in yh:ax.plot([3.0,6.10],[y,yy],color=LINE,alpha=.37,linewidth=1.05,zorder=0)
for y in yh:
 for yy in yo:ax.plot([6.50,9.33],[y,yy],color=LINE,alpha=.5,linewidth=1.25,zorder=0)
for x,t in [(2.86,'INPUT'),(6.30,'HIDDEN'),(9.57,'OUTPUT')]:ax.text(x,5.44,t,fontsize=13,ha='center',fontweight='bold',color=INK)
note(ax,'40 INT8 weights  •  6 INT32 biases  •  shift = 5  •  scores are NOT probabilities.')
save(fig,'03_nn_topology')

#4 feature definitions
fig,ax=start('Eight features in the bundled classifier','One value per window and feature; sparklines show history, not separate sensors')
features=[('Vibration RMS',r'$\sqrt{\frac{1}{N}\sum x_n^2}$'),('Vibration SD',r'$\sqrt{\frac{1}{N}\sum (x_n-\mu)^2}$'),('Vibration crest',r'$\frac{\max|x_n|}{\mathrm{RMS}(x)}$'),('Vibration excess kurtosis',r'$\frac{\mathbb{E}[(x-\mu)^4]}{\sigma^4}-3$'),('Current RMS',r'$\mathrm{RMS}(i)$'),('Current SD',r'$\sigma(i)$'),('Current crest',r'$\frac{\max|i_n|}{\mathrm{RMS}(i)}$'),('Current high-band power',r'$\frac{P_{4\!\!:\!\!12\,\mathrm{kHz}}}{P_{\mathrm{non\!\!-DC}}}$')]
for k,(label,formula) in enumerate(features):
 col=k//4;row=k%4;x=.45+col*5.76;y=4.92-row*1.18
 ax.add_patch(FancyBboxPatch((x,y-.5),5.36,.95,boxstyle='round,pad=0.04',facecolor='#F5F8FC',edgecolor='#CAD5E1',linewidth=1))
 ax.text(x+.17,y+.31,label,fontsize=13,fontweight='bold',color=BLUE if k<4 else GREEN)
 ax.text(x+.18,y-.25,formula,fontsize=14,color=INK)
note(ax,'Current high-frequency fraction uses the source implementation’s 4–12 kHz band. Definitions are in code.')
save(fig,'04_feature_equations')

#5 neural arithmetic
fig,ax=start('Bit-exact integer inference','The accelerator implements deterministic fixed-point arithmetic, not floating-point inference')
formulas=[(4.85,r'$q_i=\mathrm{clip}_{[-128,127]}\!\left(\mathrm{round}\!\left(20\,\frac{f_i-c_i}{s_i}\right)\right)$','Host calibration / INT8 encoding'),(3.81,r'$z_j=\mathrm{wrap}_{32}\!\left(b_j+\sum_i w_{ji}a_i\right)$','Signed 8×8 products, INT32 accumulator'),(2.76,r'$u_j=\mathrm{sat}_{8}(z_j\gg r)$','Arithmetic right shift + signed saturation'),(1.71,r'$a_j=\max(0,u_j)\ \ (\mathrm{hidden})$','Hidden ReLU; output logits do not use ReLU'),(.66,r'$\widehat{c}=\arg\max_j\ell_j$','Two signed logits; ties select class 0')]
for y,eq,desc in formulas:
 ax.add_patch(FancyBboxPatch((.42,y-.3),11.15,.86,boxstyle='round,pad=0.03',edgecolor='#D0DDE8',facecolor='#F6F9FC'))
 ax.text(.74,y+.12,eq,fontsize=21,ha='left',va='center',color=INK)
 ax.text(11.30,y-.12,desc,fontsize=11,ha='right',va='center',color='#61738A')
save(fig,'05_fixed_point_math')

#6 microarchitecture
fig,ax=start('FBCM_20 — DSP48E1 microarchitecture','Eight parallel multiplication lanes; mapped internal registers verified in sign-off')
box(ax,.45,4.23,2.25,.89,'Activation input','Signed INT8',BLUE,15)
box(ax,.45,2.73,2.25,.89,'BRAM weights','Signed INT8',BLUE,15)
box(ax,3.42,4.23,1.64,.89,'AREG = 1','Registered A',GREEN,13)
box(ax,3.42,2.73,1.64,.89,'BREG = 1','Registered B',GREEN,13)
arrow(ax,2.72,4.67,3.36,4.67);arrow(ax,2.72,3.17,3.36,3.17)
box(ax,5.70,3.43,1.5,1.28,'×','INT8 × INT8',BLUE,25)
arrow(ax,5.08,4.67,5.63,4.26);arrow(ax,5.08,3.17,5.63,3.76)
box(ax,7.80,3.50,1.5,1.12,'MREG = 1','Product stage',GREEN,13)
arrow(ax,7.23,4.05,7.74,4.05)
box(ax,9.93,3.50,1.55,1.12,'PREG = 1','Output stage',GREEN,13)
arrow(ax,9.33,4.05,9.87,4.05)
ax.add_patch(FancyBboxPatch((3.14,2.34),8.60,2.74,boxstyle='round,pad=.08',facecolor='none',edgecolor='#5D889C',linewidth=1.8,linestyle='--'))
ax.text(7.4,2.56,'DSP48E1 hard macro',fontsize=13,color=INK,ha='center')
box(ax,2.04,.9,7.98,.73,'Reduction tree + signed INT32 accumulation','Shift → saturation → hidden ReLU / final logits',ORANGE,14)
arrow(ax,10.71,3.45,10.71,1.26);arrow(ax,10.71,1.26,10.06,1.26)
note(ax,'Sign-off: 8 DSPs; AREG/BREG/MREG/PREG = 1. DRC = 0; synthesis retains one unused-register advisory.')
save(fig,'06_dsp_pipeline')

#7 connection/neuron inspector
fig,ax=start('Interactive neuron and connection inspection','The displayed activations are reconstructed by the Python reference, not read from FPGA internal registers')
box(ax,.35,4.0,3.25,1.11,'Selected connection','source → destination',BLUE,15)
box(ax,4.25,4.0,3.12,1.11,'Stored INT8 weight','Example: −44 / 0xD4',ORANGE,15)
box(ax,8.02,4.0,3.53,1.11,'Weighted contribution','activation × weight',GREEN,15)
arrow(ax,3.65,4.53,4.20,4.53);arrow(ax,7.42,4.53,7.97,4.53)
ax.text(.64,3.50,r'$w_{ji}=-44\quad\Rightarrow\quad \mathrm{two\!\!-complement}=\mathrm{11010100}$',fontsize=20,color=INK)
box(ax,.35,1.70,3.2,1.1,'Inputs × weights','12×5, 8×(−3), 20×4, 6×2',BLUE,13)
box(ax,4.02,1.70,3.42,1.1,'Products + bias','60 −24 +80 +12 −8',ORANGE,13)
box(ax,8.03,1.70,3.52,1.1,'Accumulator','120 before right shift',GREEN,15)
arrow(ax,3.60,2.24,3.95,2.24);arrow(ax,7.49,2.24,7.96,2.24)
note(ax,'This numerical example is illustrative. Live selections read the actual loaded model JSON.')
save(fig,'07_inspector')

#8 GUI meaning
fig,ax=start('SIM and IMP: interpreting the live result','Both engines process the same quantised feature vector; only the returned scores are compared')
box(ax,.55,3.52,3.00,1.30,'SIM · Python','Integer reference logits',BLUE,17)
box(ax,8.48,3.52,3.00,1.30,'IMP · FPGA','Returned UART logits',ORANGE,17)
box(ax,4.09,3.60,3.76,1.15,'Same input vector','Programmed weights / shift',GREEN,15)
arrow(ax,5.29,4.74,2.75,4.86);arrow(ax,6.56,4.75,9.36,4.86)
box(ax,3.25,1.55,5.55,1.13,'Compare exact signed logits','Class ID, mismatch count, cycle count',GREEN,17)
arrow(ax,2.01,3.47,4.39,2.72);arrow(ax,9.98,3.47,7.70,2.72)
ax.text(6,1.05,r'$m=\ell_{\mathrm{Damaged}}-\ell_{\mathrm{Healthy}}$',fontsize=24,color=INK,ha='center')
note(ax,'Score margin is an integer decision score. It is neither vibration nor a calibrated probability.')
save(fig,'08_sim_imp')

#9 UART AXI
fig,ax=start('Communication and IP boundaries','UART transaction control is separate from the reusable arithmetic accelerator')
blocks=[(.35,'Laptop','Python GUI'),(2.78,'USB UART','115200 baud'),(5.23,'UART bridge','Command parser'),(7.68,'AXI wrapper','Lite + Stream'),(10.10,'NPU IP','INT8 infer')]
for x,t,s in blocks:box(ax,x,3.39,1.85,1.12,t,s,BLUE if t!='NPU IP' else GREEN,14)
for k in range(4):arrow(ax,blocks[k][0]+1.87,3.95,blocks[k+1][0]-.07,3.95)
box(ax,5.15,1.55,3.05,1.01,'AXI4-Lite','Topology / weights / biases',ORANGE,15)
box(ax,8.69,1.55,2.88,1.01,'AXI4-Stream','Inputs / result',ORANGE,15)
arrow(ax,6.66,3.35,6.66,2.61);arrow(ax,9.05,3.33,10.08,2.63)
note(ax,'The FPGA returns signed logits, predicted class, status/error and core clock-cycle count.')
save(fig,'09_uart_axi')

#10 verification
fig,ax=start('FBCM_20 — verified engineering evidence','These are tested capabilities; they do not establish bearing diagnostic accuracy')
metrics=[('.95',4.7,'1,024 / 1,024','Physical FPGA parity'),('6.6',4.7,'4,096','AXI golden vectors'),('.95',3.24,'640','Independent dynamic tests'),('6.6',3.24,'11','Reset interruption points'),('.95',1.77,'0','Implemented DRC violations'),('6.6',1.77,'+1.112 ns','100 MHz setup WNS')]
for x,y,v,l in metrics:
 x=float(x); ax.add_patch(FancyBboxPatch((x,y-.37),4.52,1.08,boxstyle='round,pad=.05',facecolor='#F4F9F6',edgecolor='#A5D0BC',linewidth=1.5))
 ax.text(x+.23,y+.27,v,color=GREEN,fontsize=23,fontweight='bold')
 ax.text(x+.23,y-.15,l,color=INK,fontsize=13)
note(ax,'DSP mapping: eight DSP48E1, AREG/BREG/MREG/PREG = 1. One synthesis optimisation warning remains.')
save(fig,'10_verification')

#11 limitations
fig,ax=start('Scope and validation boundaries','Numerical hardware correctness is different from physical-condition diagnosis')
box(ax,.6,3.65,4.77,1.34,'Tested: FPGA arithmetic','Signed logits, reset, UART and latency',GREEN,16)
box(ax,6.62,3.65,4.77,1.34,'Not established: bearing accuracy','Unseen bearings, production sensors',ORANGE,15)
box(ax,.6,1.73,4.77,1.24,'Source data','Paderborn recordings under terms',BLUE,15)
box(ax,6.62,1.73,4.77,1.24,'Synthetic stimuli','Illustrative and uncalibrated',GREY,15)
arrow(ax,5.47,4.32,6.53,4.32,color=ORANGE)
note(ax,'No prediction of vibration from motor current; no 3D reconstruction; no remaining-useful-life estimate.')
save(fig,'11_limits')

#12 latency
fig,ax=start('Measured deterministic inference latency','FBCM_20 hardware test: 256 vectors per topology; internal 100 MHz clock')
labels=['8–4–2','8–16–8–2','16–16–8–2','24–16–8–2'];cycles=[68,352,480,608]
for k,(lab,v) in enumerate(zip(labels,cycles)):
 y=4.96-k*1.05;ax.text(.66,y,lab,fontsize=17,color=INK,va='center')
 ax.add_patch(FancyBboxPatch((2.75,y-.24),7.55,.48,boxstyle='round,pad=.02',facecolor='#F0F5F9',edgecolor='none'))
 ax.add_patch(FancyBboxPatch((2.75,y-.24),7.55*v/608,.48,boxstyle='round,pad=.02',facecolor=GREEN,edgecolor='none'))
 ax.text(10.55,y,f'{v} cycles   ·   {v/100:.2f} µs',fontsize=13,va='center',color=INK)
note(ax,'Excludes UART overhead, model programming and host-side feature processing.')
save(fig,'12_latency')
print('Generated',len(list(OUT.glob('*.png'))),'PNG diagrams in',OUT)
# FBCM23: redesigned orthogonal routing, larger formula cards and new topic-specific figures.
fig,ax=start('System architecture','Host processing and FPGA inference are separate engineering stages')
box(ax,.65,4.35,3.1,.9,'Recorded / virtual','Vibration and current',BLUE,15)
box(ax,4.45,4.35,3.1,.9,'Host features','Window → INT8 vector',BLUE,15)
box(ax,8.25,4.35,3.1,.9,'Shared input','Same bytes and model',GREEN,15)
arrow(ax,3.75,4.8,4.45,4.8);arrow(ax,7.55,4.8,8.25,4.8)
box(ax,1.1,2.35,4.1,1.0,'SIM / Python','Integer reference',BLUE,16)
box(ax,6.8,2.35,4.1,1.0,'IMP / FPGA','Physical accelerator',ORANGE,16)
ax.plot([9.8,9.8,3.15],[4.35,3.85,3.85],color=LINE,lw=2);arrow(ax,3.15,3.85,3.15,3.35);arrow(ax,8.85,3.85,8.85,3.35)
box(ax,3.3,.65,5.4,.95,'Exact result comparison','Signed logits and predicted class',GREEN,16)
for x,end in [(3.15,4.4),(8.85,7.6)]:
 ax.plot([x,x,end],[2.35,1.95,1.95],color=LINE,lw=2);arrow(ax,end,1.95,end,1.60)
save(fig,'01_system_flow')
fig,ax=start('Bearing anatomy and sensing','Conceptual cross-section — not a dimensional drawing')
from matplotlib.patches import Wedge
cx,cy=3.55,3.1
for r,w,c in [(2.0,.30,'#60788D'),(1.1,.28,'#60788D'),(1.60,.13,'#D2A75D')]:ax.add_patch(Wedge((cx,cy),r,0,360,width=w,facecolor=c,edgecolor=INK,lw=1))
for t in np.linspace(0,2*np.pi,8,endpoint=False):ax.add_patch(Circle((cx+1.40*np.cos(t),cy+1.40*np.sin(t)),.29,facecolor='#DCE8F1',edgecolor=INK,lw=1.5))
ax.add_patch(Wedge((cx,cy),2.0,38,49,width=.30,facecolor=RED));ax.add_patch(Wedge((cx,cy),1.1,230,245,width=.28,facecolor=RED))
for x,y,tx,ty,label in [(4.9,4.55,6.4,5.05,'Outer race / local defect'),(4.25,3.8,6.4,4.25,'Rolling element'),(4.95,3.1,6.4,3.45,'Cage'),(3.0,2.25,6.4,2.65,'Inner race / local defect')]:
 ax.annotate(label,xy=(x,y),xytext=(tx,ty),fontsize=14,color=INK,arrowprops=dict(arrowstyle='-',color=GREY,lw=1.3),va='center')
ax.text(6.4,1.55,'Vibration: contact impacts\nCurrent: indirect load signatures',fontsize=14,color=BLUE,linespacing=1.6)
note(ax,'Illustrative anatomy; the classifier does not identify individual defect locations.')
save(fig,'13_bearing')
fig,ax=start('Offline learning and deployment','Separate model development from FPGA execution')
for y,t,sub,c in [(4.65,'Labelled windows','Group by physical bearing',BLUE),(3.45,'Training and selection','Fit calibration on training groups',BLUE),(2.25,'Quantised model export','Topology, coefficients, shift',GREEN), (1.05,'Deploy and compare','Load JSON into FPGA; run inference',ORANGE)]:box(ax,2.1,y,7.8,.83,t,sub,c,16)
for y in [4.65,3.45,2.25]:arrow(ax,6,y,6,y-.37)
save(fig,'14_training')
# Uniform formula size, full expressions for both signal types.
fig,ax=start('Feature definitions','Eight scalar inputs in the bundled model')
features=[('Vibration RMS',r'$\sqrt{\frac{1}{N}\sum_n x_n^2}$'),('Vibration SD',r'$\sqrt{\frac{1}{N}\sum_n(x_n-\mu_x)^2}$'),('Vibration crest',r'$\frac{\max_n|x_n|}{\mathrm{RMS}(x)}$'),('Vibration excess kurtosis',r'$\frac{\mathrm{E}[(x-\mu_x)^4]}{\sigma_x^4}-3$'),('Current RMS',r'$\sqrt{\frac{1}{N}\sum_n i_n^2}$'),('Current SD',r'$\sqrt{\frac{1}{N}\sum_n(i_n-\mu_i)^2}$'),('Current crest',r'$\frac{\max_n|i_n|}{\mathrm{RMS}(i)}$'),('Current high-band power',r'$\frac{P_{4-12\,\mathrm{kHz}}}{P_{\mathrm{nonDC}}}$')]
for k,(label,eq) in enumerate(features):
 x=.5+(k//4)*5.65;y=4.95-(k%4)*1.18
 ax.add_patch(FancyBboxPatch((x,y-.66),5.35,1.08,boxstyle='round,pad=.03',facecolor=PALE,edgecolor=LINE))
 ax.text(x+.18,y+.23,label,fontsize=13,fontweight='bold',color=BLUE if k<4 else GREEN,va='center');ax.text(x+2.675,y-.27,eq,fontsize=21,ha='center',va='center',color=INK)
note(ax,'N: samples per window; μ: mean; σ: standard deviation.');save(fig,'04_feature_equations')

for obsolete in ("08_sim_imp", "11_limits"):
    for ext in (".png", ".svg"):
        (OUT / (obsolete + ext)).unlink(missing_ok=True)

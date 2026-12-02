"""Anti-aliased, interactive NN visualisation of the real loaded model.

Pillow supersampling improves on-screen rendering without converting reference
arithmetic into a fake hardware measurement. Clicking is handled geometrically
because the rendered image is a single canvas object.
"""
import math
import tkinter as tk
from tkinter import ttk, font
from PIL import Image, ImageDraw, ImageFont, ImageTk

BLUE='#3475B5'; GREEN='#268A69'; ORANGE='#CB7B2B'; TEXT='#20384D'; MUTED='#677A90'; INACTIVE='#CFD9E4'; EDGE='#C5D2E0'


def _font(size,heavy=False):
    import sys
    if sys.platform=='win32':
        import os
        from pathlib import Path
        path=str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / ('segoeuib.ttf' if heavy else 'segoeui.ttf'))
    else:
        path='DejaVuSans-Bold.ttf' if heavy else 'DejaVuSans.ttf'
    try:return ImageFont.truetype(path,size)
    except OSError:return ImageFont.load_default()


def draw(m):
    c=m.nn;w=c.winfo_width();h=c.winfo_height()
    if w<350 or h<230:return
    if not m.model:
        c.delete('all');c.create_text(w/2,h/2,text='Load model JSON to inspect the neural network',font=('Segoe UI',13),fill=TEXT)
        return
    model=m.model; sizes=[model['input_size'],*model['layer_sizes']]; names=model['feature_names']
    S=2;im=Image.new('RGB',(w*S,h*S),'#ffffff');d=ImageDraw.Draw(im)
    def line(x,y,X,Y,color=EDGE,width=2):d.line((round(x*S),round(y*S),round(X*S),round(Y*S)),fill=color,width=max(1,int(round(width*S))))
    def rect(x,y,X,Y,fill='#f5f8fc',outline='#d4dfea',width=1,radius=7):
        d.rounded_rectangle((round(x*S),round(y*S),round(X*S),round(Y*S)),radius=max(0,round(radius*S)),fill=fill,outline=outline,width=max(1,round(width*S)))
    def circle(x,y,r,color,outline='#ffffff',thick=2):d.ellipse((round((x-r)*S),round((y-r)*S),round((x+r)*S),round((y+r)*S)),fill=color,outline=outline,width=max(1,round(thick*S)))
    def text(x,y,caption,size=12,color=TEXT,bold=False,anchor='lt'):
        d.text((round(x*S),round(y*S)),str(caption),font=_font(round(size*S),bold),fill=color,anchor=anchor)
    def spark(vals,x,y,X,Y,color,low=None,high=None):
        if not vals:return
        good=[v for v in vals if v is not None]
        if not good:return
        low=min(good) if low is None else low; high=max(good) if high is None else high
        den=max(high-low,1e-9);pts=[]
        for j,v in enumerate(vals):
            if v is None:
                if len(pts)>1:d.line(pts,fill=color,width=3*S,joint='curve')
                pts=[];continue
            px=x+(X-x)*j/max(1,len(vals)-1);py=(y+Y)/2 if high==low else Y-(Y-y)*(v-low)/den
            pts.append((round(px*S),round(py*S)))
        if len(pts)>1:d.line(pts,fill=color,width=3*S,joint='curve')
        elif pts:d.ellipse((pts[0][0]-3,pts[0][1]-3,pts[0][0]+3,pts[0][1]+3),fill=color)
    body_top=76;body_bottom=h-25;body_height=max(1,body_bottom-body_top)
    card_left=int(w*.733);card_right=w-13
    fx0=12;feature_right=int(w*.304)
    x0=int(w*.339);x_last=int(w*.676)
    xs=[x0+(x_last-x0)*i/(len(sizes)-1) for i in range(len(sizes))]
    layers=[]
    for k,n in enumerate(sizes):
        frac=.95 if k==0 else .78 if k<len(sizes)-1 else .42
        extent=body_height*frac
        layers.append([(xs[k], (body_top+body_bottom)/2 +extent*((i+.5)/n-.5)) for i in range(n)])
    text((fx0+feature_right)/2,15,'COMMON INPUT FEATURES',13,TEXT,True,'mt')
    for k,x in enumerate(xs):text(x,15,'INPUT' if k==0 else 'OUTPUT' if k==len(sizes)-1 else f'HIDDEN {k}',13,TEXT,True,'mt')
    text((card_left+card_right)/2,15,'INFERENCE OUTPUTS',13,TEXT,True,'mt')
    if len(sizes)>4:text((x0+x_last)/2,45,'Dense configurable network',11,MUTED,False,'mt')
    # Edges are drawn before node and feature cards.
    hit=[]
    highlight=m.selection
    for k,(src,dst) in enumerate(zip(layers,layers[1:])):
        for i,(x,y) in enumerate(src):
            for j,(X,Y) in enumerate(dst):
                weight=int(model['weights'][k][j][i]);sel=('edge',k,i,j)
                chosen=highlight==sel
                color=(BLUE if weight>0 else ORANGE if weight<0 else INACTIVE) if m.weight_plot.get() else EDGE
                thick=1.15 + 3*abs(weight)/127 if m.weight_plot.get() else 1.2
                line(x,y,X,Y,ORANGE if chosen else color,6 if chosen else thick)
                hit.append(('edge',sel,x,y,X,Y))
    # All input features share an integer activation vector, not physical sensor outputs from the FPGA.
    n=sizes[0];spacing=body_height*.95/n;fsize=12 if spacing>=43 else 10 if spacing>=26 else 9
    for i,(x,y) in enumerate(layers[0]):
        half=min(spacing*.47,38);y0=max(body_top+1,y-half);y1=min(body_bottom-1,y+half)
        selected=highlight==('node',0,i)
        color=BLUE if 'vibration' in names[i] else GREEN
        rect(fx0,y0,feature_right,y1,'#eef6fc' if selected else '#f5f8fc',color if selected else '#d7e1ec',2 if selected else 1,5)
        nice={'vibration_excess_kurtosis':'Vibration kurtosis','current_high_band_power_fraction':'Current HF power'}.get(names[i],names[i].replace('_',' ').capitalize())
        label_size=max(8,min(12,fsize))
        text(fx0+10,y0+6,nice,label_size,color,True)
        if y1-y0>=30:
            vals=[v[i] for v in m.feature_history]
            line(fx0+10,y1-10,feature_right-10,y1-10,'#DAE4EF',1)
            spark(vals,fx0+10,y0+24,feature_right-10,y1-10,color)
        line(feature_right+2,y,x-11,y,'#B9C8D7',1.6)
    # Neurons drawn last, with enough size to be clicked.
    for k,layer in enumerate(layers):
        for i,(x,y) in enumerate(layer):
            r=11 if k==0 else 15 if k<len(layers)-1 else 17
            if len(layer)>12:r=8
            selected=highlight==('node',k,i)
            color=(BLUE if 'vibration' in names[i] else GREEN) if k==0 else '#91A0B6' if k<len(layers)-1 else GREEN if i==0 else ORANGE
            if m.activity_plot.get() and m.trace_data:
                if m.trace_data[0][k][i]==0: color='#BBC9D8'
            if selected:circle(x,y,r+4,'#fbd596',outline=ORANGE,thick=2)
            circle(x,y,r,color,outline='white',thick=2)
            hit.append(('node',('node',k,i),x,y,r))
            if k==len(layers)-1:
                lab=['Healthy','Damaged'][i] if i<2 else f'Class {i}'
                text(x,y-28,lab,11,TEXT,True,'mm')
    # Results: large, separated text blocks and histories, never superimposed.
    rows=m.pairs[-100:];latest=rows[-1] if rows else {}
    margins=[r[key][1]-r[key][0] for r in rows for key in ('reference','fpga') if r[key] is not None]
    low=min([0,*margins]);high=max([1,*margins]); gap=17
    box_height=(body_height-gap)/2
    for key,title,color,y,enabled in [('reference','SIM  /  PYTHON',BLUE,body_top,m.sim_plot.get()),('fpga','IMP  /  FPGA',ORANGE,body_top+box_height+gap,m.imp_plot.get())]:
        by=y+box_height
        rect(card_left,y,card_right,by,fill='#f8faff',outline=color,width=2,radius=9)
        center=(card_left+card_right)/2
        size=13 if card_right-card_left>=180 else 11
        text(center,y+14,title,size,color,True,'mt')
        v=latest.get(key)
        if v is None: lab='Awaiting result';txtcol=MUTED;score='No signed scores yet'
        else:
            lab=m.class_name(max(range(len(v)),key=lambda j:v[j])).upper();txtcol=GREEN if lab=='HEALTHY' else ORANGE;score='Scores   '+', '.join(str(k) for k in v)
        text(center,y+44,lab,17 if box_height>=155 else 13,txtcol,True,'mt')
        text(center,y+72,score,11,TEXT,False,'mt')
        if box_height>=130:
            xx=card_left+18;XX=card_right-18;yy=y+93;YY=max(yy+14,by-37)
            line(xx,YY,XX,YY,'#B9C8D7',1)
            zero=YY-(YY-yy)*(0-low)/max(high-low,1e-12)
            line(xx,zero,XX,zero,'#D4DEE8',1)
            if enabled:spark([None if r[key] is None else r[key][1]-r[key][0] for r in rows],xx,yy,XX,YY,color,low,high)
            text(center,by-21,'Score margin · window history' if enabled else 'History plot hidden',10,MUTED,False,'mt')
    # Compact footer clearly identifies numerical evidence versus clinical/diagnostic performance.
    # Canvas renders into a single supersampled image, click mapping remains in logical pixels.
    m.nn_info.set(' → '.join(map(str,sizes))+f'    |    {sum(a*b for a,b in zip(sizes,sizes[1:]))} INT8 weights    |    {sum(sizes[1:])} INT32 biases    |    Loaded model only')
    picture=ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS),master=c)
    c.delete('all');c.create_image(0,0,image=picture,anchor='nw');m._nn_picture=picture;m._nn_hit=hit
    if not getattr(m,'_nn_click_bound',False):
        c.bind('<Button-1>',lambda event:_click(m,event.x,event.y));m._nn_click_bound=True


def _click(m,x,y):
    hit=getattr(m,'_nn_hit',[])
    # Select neurons first, then proximity to connection segments.
    for item in reversed(hit):
        if item[0]=='node' and math.hypot(x-item[2],y-item[3])<=max(13,item[4]+5):
            m.selection=item[1];draw(m);m.inspect(item[1]);return
    best=(float('inf'),None)
    for item in hit:
        if item[0]!='edge':continue
        _,sel,x1,y1,x2,y2=item
        a=x2-x1;b=y2-y1;t=max(0,min(1,((x-x1)*a+(y-y1)*b)/max(1,a*a+b*b)))
        dist=math.hypot(x-(x1+t*a),y-(y1+t*b))
        if dist<best[0]:best=(dist,sel)
    if best[0]<9:
        m.selection=best[1];draw(m);m.inspect(best[1])


def inspect(m,sel):
    model=m.model
    if not model:return
    m.selection=sel
    kind,l,i,*rest=sel;t=m.trace_data
    lines=['SOURCE: LOADED MODEL JSON / PYTHON INTEGER REFERENCE','FPGA internal activations are NOT read back over UART.','']
    if kind=='edge':
        j=rest[0];weight=int(model['weights'][l][j][i])
        lines += ['SELECTED CONNECTION',f'Layer {l} neuron {i} → layer {l+1} neuron {j}',f'Weight (signed INT8)          {weight}',f'Hexadecimal (two complement)  0x{weight&255:02X}',f'Binary (8 bits)              {weight&255:08b}',f'Weight address               {l*1024+j*32+i}']
        if t:lines += [f'Current source activation      {t[0][l][i]}',f'Product                        {weight*t[0][l][i]}']
    elif l==0:
        lines+=['INPUT FEATURE',model['feature_names'][i],f'Calibration centre    {model["feature_center"][i]:.8g}',f'Calibration scale     {model["feature_scale"][i]:.8g}']
        if t and m.feature_history:lines += [f'Raw feature           {m.feature_history[-1][i]:.8g}',f'Quantised INT8        {t[0][0][i]}']
    else:
        lines += ['HIDDEN NEURON' if l<len(model['layer_sizes']) else 'OUTPUT NEURON',f'Layer {l}, neuron {i}',f'Bias     {model["biases"][l-1][i]}',f'Weights  {model["weights"][l-1][i]}',f'Right shift: {model["shift"]}']
        if t:lines += ['']+[f'{k.replace("_"," ").title():<20} {v}' for k,v in t[1][l-1][i].items()]
        if l==len(model['layer_sizes']) and m.pairs and m.pairs[-1].get('fpga') is not None:
            lines += ['',f'Latest actual FPGA logit     {m.pairs[-1]["fpga"][i]}']
    if not t:lines.extend(['','Run inference to populate the current host-side arithmetic trace.'])
    win=tk.Toplevel(m);win.title('Neuron / connection inspector — actual coefficients');win.geometry('670x510');win.minsize(490,340)
    panel=ttk.Frame(win,padding=12);panel.pack(fill='both',expand=True)
    txt=tk.Text(panel,wrap='word',font=('Consolas',11),bg='#f8fafc',fg=TEXT,padx=18,pady=14,spacing3=9)
    bar=ttk.Scrollbar(panel,command=txt.yview);txt.configure(yscrollcommand=bar.set)
    bar.pack(side='right',fill='y');txt.pack(side='left',fill='both',expand=True)
    for row in lines:txt.insert('end',row+'\n')
    txt.config(state='disabled');ttk.Button(win,text='Close',command=win.destroy).pack(pady=(0,10))

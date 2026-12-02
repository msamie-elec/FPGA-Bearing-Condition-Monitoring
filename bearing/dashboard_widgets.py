"""Original vector illustrations; no external image assets required."""
import math
from tkinter import font

def rig(c, condition, severity, phase):
    c.delete('all'); w=c.winfo_width(); h=c.winfo_height()
    pad=font.nametofont("TkDefaultFont").metrics("linespace")+14
    # Fit the actual drawing bounds, not an oversized nominal viewport.
    s=min(max(1,w-16)/297,max(1,h-pad-8)/124)
    ox=(w-297*s)/2-15*s; oy=pad+(h-pad-124*s)/2-18*s
    def rect(x,y,X,Y,**kw): c.create_rectangle(ox+x*s,oy+y*s,ox+X*s,oy+Y*s,**kw)
    def circle(x,y,r,**kw): c.create_oval(ox+(x-r)*s,oy+(y-r)*s,ox+(x+r)*s,oy+(y+r)*s,**kw)
    rect(15,48,145,112,fill='#52677b',outline=''); rect(145,72,220,88,fill='#aab8c4',outline='')
    for i in range(8): rect(23+i*15,40,29+i*15,120,fill='#8195a6',outline='')
    circle(250,80,62,fill='#aab8c4',outline='#52677b',width=2); circle(250,80,51,fill='#26394a',outline='')
    for i in range(8):
        a=i*math.pi/4+phase; circle(250+40*math.cos(a),80+40*math.sin(a),10,fill='#e0e8ee',outline='#8195a6')
    circle(250,80,28,fill='#aab8c4',outline='white'); circle(250,80,18,fill='#52677b',outline='')
    if condition in ('outer','inner','ball','cage') and severity>0:
        r={'outer':55,'inner':28,'ball':40,'cage':47}[condition]; a=-.8 if condition=='outer' else phase-.8
        circle(250+r*math.cos(a),80+r*math.sin(a),3+severity*5,fill='#e46a46',outline='white')
    c.create_text(w/2,8,text='Motor / bearing • illustrative',anchor='n',fill='#334155')

def topology(model):
    return (model['input_size'], *model['layer_sizes']) if model else (8,16,8,2)

def network(c, winner=None, model=None):
    c.delete('all'); w=c.winfo_width(); h=c.winfo_height()
    if w<60 or h<60: return
    sizes=topology(model); dx=(w-44)/(len(sizes)-1)
    layers=[]
    for k,n in enumerate(sizes):
        step=min(20,(h-52)/max(1,n-1))
        layers.append([(22+k*dx,h/2+(i-(n-1)/2)*step) for i in range(n)])
    for a,b in zip(layers,layers[1:]):
        for x,y in a:
            for X,Y in b: c.create_line(x,y,X,Y,fill='#d4e0e8')
    for k,layer in enumerate(layers):
        n=len(layer); r=min(5,dx/5,(h-52)/max(1,n-1)*.38)
        for i,(x,y) in enumerate(layer):
            c.create_oval(x-r,y-r,x+r,y+r,fill=('#15966c' if k==len(layers)-1 and i==winner else '#39769e'),outline='',tags=('neuron',f'layer{k}'))
        x=layer[0][0]
        c.create_text(x,10,text='In' if k==0 else 'Out' if k==len(layers)-1 else f'H{k}',fill='#334155')
        c.create_text(x,h-12,text=str(n),fill='#334155')

def board(c,connected,model=False,activity=False):
    c.delete('all'); w=c.winfo_width(); h=c.winfo_height()
    if w<80 or h<65:return
    line=font.nametofont("TkDefaultFont").metrics("linespace"); bh=h-line-16
    c.create_rectangle(w*.1,12,w*.9,bh,fill='#245d50',outline='#183d36',width=2)
    for x in (.18,.78):
        for i in range(8):c.create_rectangle(w*x,20+i*(bh-30)/8,w*x+8,24+i*(bh-30)/8,fill='#d9b96b',outline='')
    c.create_rectangle(w*.38,bh*.30,w*.62,bh*.65,fill='#26333c',outline='#a4b5bf'); c.create_text(w*.5,bh*.475,text='Artix-7',fill='white')
    for i,on in enumerate((connected,model,activity)):
        x=w*(.35+i*.15); y=bh*.83
        c.create_oval(x-4,y-4,x+4,y+4,fill='#39d98a' if on else '#aab4bd',outline='')
    c.create_text(w/2,h-5,text='Arty A7 • logical status',anchor='s',fill='#334155')

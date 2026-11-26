"""Original vector illustrations; no external image assets required."""
import math

def rig(c, condition, severity, phase):
    c.delete('all'); w=max(c.winfo_width(),300); h=max(c.winfo_height(),150)
    s=min(w/340,h/150); ox=(w-340*s)/2; oy=(h-150*s)/2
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
    c.create_text(w/2,12,text='Motor / bearing • illustrative',fill='#334155')

def topology(model):
    return (model['input_size'], *model['layer_sizes']) if model else (8,16,8,2)

def network(c, winner=None, model=None):
    c.delete('all'); w=c.winfo_width(); h=c.winfo_height()
    if w<60 or h<60: return
    sizes=topology(model); dx=(w-44)/(len(sizes)-1)
    layers=[]
    for k,n in enumerate(sizes):
        step=min(20,(h-52)/max(1,n-1))
        layers.append([(22+k*dx,(h-10)/2+(i-(n-1)/2)*step) for i in range(n)])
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

def board(c,connected):
    c.delete('all'); w=max(c.winfo_width(),200); h=max(c.winfo_height(),100)
    c.create_rectangle(w*.1,12,w*.9,h-25,fill='#245d50',outline='#183d36',width=2)
    for x in (.18,.78):
        for i in range(8):c.create_rectangle(w*x,20+i*(h-55)/8,w*x+8,24+i*(h-55)/8,fill='#d9b96b',outline='')
    c.create_rectangle(w*.38,h*.24,w*.62,h*.58,fill='#26333c',outline='#a4b5bf'); c.create_text(w*.5,h*.41,text='Artix-7',fill='white')
    c.create_oval(w*.72,h*.65,w*.72+8,h*.65+8,fill='#39d98a' if connected else '#aab4bd',outline='')
    c.create_text(w/2,h-10,text='Arty A7 • schematic illustration',fill='#334155')

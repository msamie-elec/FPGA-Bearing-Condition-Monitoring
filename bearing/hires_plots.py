"""Supersampled signal/FFT visualisation. All curves originate on the host."""
import numpy as np
from PIL import Image, ImageDraw, ImageTk
from .live_network import _font,BLUE,GREEN,TEXT,MUTED


def draw_plots(m):
    c=m.canvas;w=c.winfo_width();h=c.winfo_height();a=m.analysis
    if w<150 or h<250 or a is None:return
    S=2;im=Image.new('RGB',(w*S,h*S),'white');d=ImageDraw.Draw(im)
    def t(x,y,v,size=12,anchor='lt',color=TEXT,bold=False):d.text((round(x*S),round(y*S)),str(v),font=_font(round(size*S),bold),fill=color,anchor=anchor)
    def line(x,y,X,Y,color='#c8d6e2',size=1):d.line((round(x*S),round(y*S),round(X*S),round(Y*S)),fill=color,width=max(1,round(size*S)))
    specs=[('Vibration  ·  time (s)',a.time,a.vibration,BLUE),('Motor current  ·  time (s)',a.time,a.current,GREEN),('Vibration spectrum  ·  Hz',a.frequency_hz,a.vibration_amplitude,BLUE),('Current spectrum  ·  Hz',a.frequency_hz,a.current_amplitude,GREEN)]
    band=h/4
    for j,(name,x,y,color) in enumerate(specs):
        x=np.asarray(x);y=np.asarray(y)
        if j>=2:
            if m.fft_range.get()!='Full':
                keep=x<=float(m.fft_range.get());x=x[keep];y=y[keep]
            if m.fft_log.get():y=20*np.log10(np.maximum(y,1e-12));name+='  ·  dB re 1 unit'
        if not len(x):continue
        y0=j*band;top=y0+43;bottom=y0+band-35
        if bottom<=top:continue
        x1=110;X=w-28
        if j>0:line(0,y0,w,y0,'#e9eef3',1)
        t(14,y0+13,name,17,'lt',TEXT,True)
        yy_min=float(np.min(y));yy_max=float(np.max(y));span=max(yy_max-yy_min,1e-12)
        line(x1,top,x1,bottom);line(x1,bottom,X,bottom)
        if yy_min<0<yy_max:
            py=bottom-(0-yy_min)*(bottom-top)/span;line(x1,py,X,py,'#e1e9ef',1)
        t(x1-7,top,f'{yy_max:.3g}',16,'ra',MUTED)
        t(x1-7,bottom,f'{yy_min:.3g}',16,'rd',MUTED)
        t(x1,bottom+8,f'{x[0]:.3g}',16,'lt',MUTED)
        t(X,bottom+8,f'{x[-1]:.4g}',16,'rt',MUTED)
        # Preserve narrow impulses with min/max envelopes for densely sampled windows.
        if len(x) > (X-x1)*2:
            xx=np.linspace(0,len(x),max(2,int(X-x1))+1).astype(int)
            for k in range(len(xx)-1):
                seg=y[xx[k]:max(xx[k]+1,xx[k+1])]
                if len(seg):
                    vmin=float(np.min(seg));vmax=float(np.max(seg))
                    xpix=x1+(X-x1)*(k+.5)/len(xx)
                    ylow=bottom-(vmin-yy_min)*(bottom-top)/span
                    yhigh=bottom-(vmax-yy_min)*(bottom-top)/span
                    line(xpix,yhigh,xpix,ylow,color,1.15)
        else:
            pix=[];xspan=max(float(x[-1]-x[0]),1e-12)
            for k in range(len(x)):
                px=x1+(X-x1)*(x[k]-x[0])/xspan
                py=bottom-(y[k]-yy_min)*(bottom-top)/span
                pix.append((round(px*S),round(py*S)))
            if len(pix)>1:d.line(pix,fill=color,width=2*S,joint='curve')
    pic=ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS),master=c)
    c.delete('all');c.create_image(0,0,anchor='nw',image=pic);m._plot_picture=pic

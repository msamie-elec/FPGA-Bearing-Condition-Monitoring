"""Versioned feature bank shared by training and replay; no assumed bearing geometry."""
import numpy as np
from scipy.signal import hilbert
from .features import FEATURE_NAMES, extract_features
EXTRA=('vibration_skewness','vibration_spectral_entropy','vibration_centroid_fraction','vibration_band_0_1k','vibration_band_1_4k','vibration_band_4_12k','vibration_band_12_24k','envelope_crest','envelope_kurtosis','envelope_band_20_200','envelope_band_200_1000','envelope_entropy','current_kurtosis','current_entropy','current_band_100_1000','current_band_1000_4000')
NAMES=FEATURE_NAMES+EXTRA

def spectrum(x,fs):
 p=abs(np.fft.rfft((x-x.mean())*np.hanning(len(x))))**2; p[0]=0
 return np.fft.rfftfreq(len(x),1/fs),p/max(p.sum(),1e-30)
def band(f,p,a,b):return p[(f>=a)&(f<b)].sum()
def entropy(p):
 q=p[p>0]; return -np.sum(q*np.log(q))/np.log(len(p))
def moments(x):
 z=x-x.mean(); s=z.std(); return (np.mean((z/s)**3),np.mean((z/s)**4)-3) if s>1e-12 else (0.,0.)
def extract(v,c,fs):
 v=np.asarray(v,float);c=np.asarray(c,float); base=extract_features(v,c,fs)
 f,p=spectrum(v,fs); _,q=spectrum(c,fs); e=abs(hilbert(v-v.mean())); _,r=spectrum(e,fs)
 return np.r_[base,moments(v)[0],entropy(p),np.dot(f,p)/(fs/2),*[band(f,p,a,b) for a,b in [(0,1000),(1000,4000),(4000,12000),(12000,24000)]],e.max()/max(np.sqrt(np.mean(e**2)),1e-12),moments(e)[1],band(f,r,20,200),band(f,r,200,1000),entropy(r),moments(c)[1],entropy(q),band(f,q,100,1000),band(f,q,1000,4000)]

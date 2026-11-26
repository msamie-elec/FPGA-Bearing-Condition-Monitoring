"""Synthetic bearing signals for engineering stimulus, not diagnostic evidence."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class BearingConfig:
    rpm: float = 1500
    elements: int = 8
    diameter_ratio: float = 0.2
    contact_angle_deg: float = 0
    condition: str = "healthy"
    severity: float = 0.5
    load: float = 1.0
    noise: float = 0.05
    sample_rate: int = 64000
    duration: float = 1.0
    seed: int = 42

def frequencies(c):
    fr = c.rpm / 60
    q = c.diameter_ratio * np.cos(np.deg2rad(c.contact_angle_deg))
    return {"healthy": 0., "outer": c.elements*fr*(1-q)/2,
            "inner": c.elements*fr*(1+q)/2,
            "ball": fr*(1-q*q)/(2*c.diameter_ratio),
            "cage": fr*(1-q)/2}

def generate(c= BearingConfig()):
    """Return time, vibration and current in arbitrary synthetic units."""
    if not (600 <= c.rpm <= 3600 and 0 <= c.severity <= 1
            and 0 <= c.noise <= 1 and 0.1 <= c.load <= 2
            and 0 < c.diameter_ratio < 1 and c.elements >= 3
            and 0 <= c.contact_angle_deg < 90
            and 32000 <= c.sample_rate <= 192000 and 0.1 <= c.duration <= 10):
        raise ValueError("Invalid simulator parameters")
    fs = c.sample_rate
    t = np.arange(round(fs*c.duration))/fs
    rng = np.random.default_rng(c.seed)
    fr = c.rpm/60
    f = frequencies(c)[c.condition]
    vib = c.load*(0.15*np.sin(2*np.pi*fr*t)+0.04*np.sin(4*np.pi*fr*t))
    cur = c.load*np.sin(2*np.pi*50*t)
    if f and c.severity:
        phase = np.mod(t*f,1)
        dt = phase/f
        envelope = np.exp(-dt*700)
        modulation = 0.7+0.3*np.cos(2*np.pi*fr*t) if c.condition == "inner" else 1.
        vib += c.severity*c.load*modulation*envelope*np.sin(2*np.pi*3000*dt)
        # Illustrative current sidebands and high-frequency response, uncalibrated.
        cur *= 1+0.1*c.severity*np.cos(2*np.pi*f*t)
        cur += 0.03*c.severity*c.load*envelope*np.sin(2*np.pi*6000*dt)
    vib += c.noise*rng.standard_normal(len(t))
    cur += c.noise*rng.standard_normal(len(t))
    return t,vib,cur

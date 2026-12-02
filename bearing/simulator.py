"""Reproducible, uncalibrated bearing stimulus; never diagnostic evidence.

All amplitudes are arbitrary units. Load and severity are dimensionless knobs,
not measured force, damage dimensions or remaining useful life.
"""
from dataclasses import dataclass
import numpy as np

CONDITIONS = ("healthy", "outer", "inner", "ball", "cage")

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
    electrical_frequency: float = 50.0
    resonance_frequency: float = 3000.0
    damping_rate: float = 700.0
    ball_impact_multiplier: int = 1

def validate(c):
    """Reject nonfinite/ambiguous parameters before allocating signal arrays."""
    numeric = (c.rpm, c.diameter_ratio, c.contact_angle_deg, c.severity,
               c.load, c.noise, c.sample_rate, c.duration,
               c.electrical_frequency, c.resonance_frequency, c.damping_rate)
    if not all(np.isscalar(v) and np.isfinite(v) for v in numeric):
        raise ValueError("Simulator parameters must be finite numbers")
    if c.condition not in CONDITIONS:
        raise ValueError(f"Unknown condition {c.condition!r}; choose {CONDITIONS}")
    if not (isinstance(c.elements, (int, np.integer)) and not isinstance(c.elements, bool)
            and 3 <= c.elements <= 32
            and isinstance(c.seed, (int, np.integer)) and not isinstance(c.seed, bool)
            and 0 <= c.seed < 2**64
            and c.ball_impact_multiplier in (1, 2)):
        raise ValueError("Invalid geometry, seed or ball impact multiplier")
    if not (600 <= c.rpm <= 3600 and 0 <= c.severity <= 1
            and 0 <= c.noise <= 1 and 0.1 <= c.load <= 2
            and 0 < c.diameter_ratio < 1
            and 0 <= c.contact_angle_deg < 90
            and 32000 <= c.sample_rate <= 192000 and 0.1 <= c.duration <= 10
            and 1 <= c.electrical_frequency <= 1000
            and 100 <= c.resonance_frequency < c.sample_rate / 4
            and 1 <= c.damping_rate <= 10000):
        raise ValueError("Invalid simulator parameters")
    fr = c.rpm / 60
    q = c.diameter_ratio * np.cos(np.deg2rad(c.contact_angle_deg))
    highest_impact = max(c.elements*fr*(1+q)/2,
                         c.ball_impact_multiplier*fr*(1-q*q)/(2*c.diameter_ratio))
    if highest_impact >= c.sample_rate / 2:
        raise ValueError("Geometry creates an impact frequency above Nyquist")
    return c

def frequencies(c):
    validate(c)
    fr = c.rpm / 60
    q = c.diameter_ratio * np.cos(np.deg2rad(c.contact_angle_deg))
    return {"healthy": 0., "outer": c.elements*fr*(1-q)/2,
            "inner": c.elements*fr*(1+q)/2,
            "ball": fr*(1-q*q)/(2*c.diameter_ratio),
            "cage": fr*(1-q)/2}

def generate(c= BearingConfig()):
    """Return time, vibration and current in arbitrary synthetic units."""
    validate(c)
    fs = c.sample_rate
    t = np.arange(round(fs*c.duration))/fs
    rng = np.random.default_rng(c.seed)
    fr = c.rpm/60
    f = frequencies(c)[c.condition]
    if c.condition == "ball":
        f *= c.ball_impact_multiplier
    vib = c.load*(0.15*np.sin(2*np.pi*fr*t)+0.04*np.sin(4*np.pi*fr*t))
    cur = c.load*np.sin(2*np.pi*c.electrical_frequency*t)
    if f and c.severity:
        phase = np.mod(t*f,1)
        dt = phase/f
        envelope = np.exp(-dt*c.damping_rate)
        modulation = 0.7+0.3*np.cos(2*np.pi*fr*t) if c.condition == "inner" else 1.
        vib += c.severity*c.load*modulation*envelope*np.sin(2*np.pi*c.resonance_frequency*dt)
        # Illustrative current sidebands and high-frequency response, uncalibrated.
        cur *= 1+0.1*c.severity*np.cos(2*np.pi*f*t)
        cur += 0.03*c.severity*c.load*envelope*np.sin(2*np.pi*6000*dt)
    vib += c.noise*rng.standard_normal(len(t))
    cur += c.noise*rng.standard_normal(len(t))
    return t,vib,cur

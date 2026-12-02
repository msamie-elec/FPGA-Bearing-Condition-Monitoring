"""Read-only presentation of recording provenance; no inference changes."""
import csv
import re
from pathlib import Path


def recording_fields(provenance, manifest=None):
    manifest = manifest or Path(__file__).with_name('paderborn_labels_official.csv')
    p = provenance
    code = re.fullmatch(r'N(\d+)_M(\d+)_F(\d+)', p['operating_condition'], re.I)
    number = re.search(r'_(\d+)\.mat$', p['source_file'], re.I)
    with open(manifest, newline='', encoding='utf-8-sig') as f:
        label = next((r for r in csv.DictReader(f) if r['bearing_id'] == p['bearing_id']), {})
    return [
        ('Bearing specimen', p['bearing_id']),
        ('Known condition', {0:'Healthy', 1:'Damaged'}.get(p['ground_truth'], 'Unknown')),
        ('Damage location', label.get('damage_location', 'Unknown').replace('_',' ').capitalize()),
        ('Damage origin', label.get('damage_origin', 'Unknown').replace('_',' ').capitalize()),
        ('Rotational speed', f'{int(code[1])*100:,} RPM' if code else 'Unknown'),
        ('Load torque', f'{int(code[2])/10:g} Nm' if code else 'Unknown'),
        ('Radial force', f'{int(code[3])*100:,} N' if code else 'Unknown'),
        ('Recording number', number[1] if number else 'Unknown'),
        ('Recorded samples', f"{p['samples']:,}"),
        ('Effective sample rate', f"{p['effective_sample_rate_hz']/1000:.3f} kHz"),
    ]

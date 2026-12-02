"""Prepare a local environment and launch the workstation; no FPGA required."""
from pathlib import Path
import os
import subprocess
import sys
import venv
import hashlib

ROOT = Path(__file__).resolve().parents[1]

def main():
    os.chdir(ROOT)
    model = ROOT / 'build/bearing/topology_search/bearing_model.json'
    if not model.is_file():
        raise SystemExit('Bundled model missing. Extract the complete project ZIP.')
    env = ROOT / '.venv'
    python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not python.is_file():
        print('Creating local Python environment...', flush=True)
        venv.EnvBuilder(with_pip=True).create(env)
    req = ROOT / 'bearing/requirements.txt'
    deps = ['nicegui==3.19.0', 'pytest']
    stamp = env / '.fbcm-dependencies'
    signature = hashlib.sha256(req.read_bytes() + ' '.join(deps).encode()).hexdigest()
    if not stamp.is_file() or stamp.read_text() != signature:
        print('Installing application dependencies (first launch)...', flush=True)
        subprocess.check_call([str(python), '-m', 'pip', 'install', '-r', str(req), *deps])
        stamp.write_text(signature)
    print('Opening application. Ctrl+C stops the local server.', flush=True)
    return subprocess.call([str(python), '-m', 'bearing.web_monitor'])

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(0)

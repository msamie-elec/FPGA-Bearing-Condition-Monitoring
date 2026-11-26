"""Repository-local entry point. Run with build/venv/Scripts/python.exe on Windows."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'


def run(name, command, cwd=ROOT, timeout=300):
    logs = BUILD / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    print('RUN', subprocess.list2cmdline([str(x) for x in command]), flush=True)
    try:
        result = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, timeout=timeout)
        output, code = result.stdout, result.returncode
    except subprocess.TimeoutExpired as exc:
        captured = exc.stdout or ''
        if isinstance(captured, bytes):
            captured = captured.decode('utf-8', errors='replace')
        output, code = captured + '\n' + str(exc), 124
    except OSError as exc:
        output, code = str(exc), 127
    (logs / (name + '.log')).write_text(output, encoding='utf-8')
    (logs / (name + '.json')).write_text(json.dumps(
        {'command': [str(x) for x in command], 'cwd': str(cwd), 'exit_code': code}, indent=2))
    print(output, end='')
    print('EXIT', code, flush=True)
    if code:
        raise SystemExit(code)


def tool(name):
    value = os.environ.get(name.upper()) or shutil.which(name)
    if not value:
        raise SystemExit(f'Missing {name}; add it to PATH or set {name.upper()} to its executable path.')
    return value


def integrity():
    run('integrity', [sys.executable, 'scripts/check_ip.py'])


def rtl(backend, distro):
    integrity()
    if backend == 'wsl':
        posix_root = '/mnt/' + ROOT.drive[0].lower() + ROOT.as_posix()[2:]
        run('rtl_wsl', [tool('wsl'), '-d', distro, '--cd', posix_root,
                        '--exec', 'bash', 'scripts/test_ip.sh'])
        return
    ip = ROOT / 'ip/neural_accelerator'
    run('golden', [sys.executable, str(ip / 'host/reference_scalable.py'), str(BUILD)])
    for tb in ('tb_npu_accelerator_ip', 'tb_npu_corner_cases'):
        output = BUILD / (tb + '.vvp')
        run(tb + '_compile', [tool('iverilog'), '-g2012', '-Wall', '-s', tb, '-o', str(output),
            *[str(ip / 'rtl' / f) for f in ('npu_weight_bank.sv', 'npu_scalable_core.sv', 'npu_accelerator_ip.sv')],
            str(ip / 'tb' / (tb + '.sv'))])
        run(tb, [tool('vvp'), str(output)], timeout=120)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['integrity', 'rtl', 'python', 'simulator', 'verify', 'synth', 'implement'])
    parser.add_argument('--project', help='Existing integrated .xpr beneath root build/; required for implement')
    parser.add_argument('--backend', choices=['native', 'wsl'], default='wsl' if os.name == 'nt' else 'native')
    parser.add_argument('--distro', default='Ubuntu-24.04')
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    # Keep Python bytecode out of source directories, including child processes.
    os.environ['PYTHONPYCACHEPREFIX'] = str(BUILD / 'pycache')
    temp = BUILD / 'tmp'
    temp.mkdir(exist_ok=True)
    for name in ('TMP', 'TEMP', 'TMPDIR'):
        os.environ[name] = str(temp)
    if args.action in ('integrity', 'verify'):
        integrity()
    if args.action in ('rtl', 'verify'):
        rtl(args.backend, args.distro)
    if args.action in ('python', 'verify', 'simulator'):
        pattern = 'test_bearing_simulator.py' if args.action == 'simulator' else 'test*.py'
        run(args.action + '_tests', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', pattern, '-v'])
    if args.action in ('synth', 'implement'):
        integrity()
        out = BUILD / 'vivado' / args.action
        out.mkdir(parents=True, exist_ok=True)
        extra = []
        if args.action == 'implement':
            if not args.project:
                parser.error('implement requires --project: an integrated, constrained project in build/')
            project = Path(args.project).resolve()
            if not project.is_relative_to(BUILD) or project.suffix != '.xpr' or not project.is_file():
                parser.error('--project must be an existing .xpr inside build/')
            extra = [str(project)]
        run(args.action, [tool('vivado'), '-mode', 'batch', '-source',
            str(ROOT / 'scripts/vivado_engineering.tcl'), '-log', str(out / 'vivado.log'),
            '-journal', str(out / 'vivado.jou'), '-tclargs', args.action, str(ROOT), *extra],
            cwd=out, timeout=3600)


if __name__ == '__main__':
    main()

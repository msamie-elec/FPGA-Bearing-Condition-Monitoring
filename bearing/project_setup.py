"""Single entry point for deployment and verification instructions."""
from pathlib import Path
import json
from nicegui import ui

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring'
EDGE_AI = 'https://github.com/msamie-elec/FPGA-Edge-AI-Inference-Accelerator'
DEFAULT_DATASET = 'data/'

def dataset_path(value):
    path = Path(value or DEFAULT_DATASET).expanduser()
    return path if path.is_absolute() else ROOT / path

DATA = 'https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download'
BUILD = '''source vivado/create_bearing_project.tcl
launch_simulation
run all
close_sim
launch_runs synth_1 -jobs 4
wait_on_run synth_1
launch_runs impl_1 -jobs 4
wait_on_run impl_1
open_run impl_1
report_timing_summary
report_drc'''
REPORTS = '\n'.join(['file mkdir engineering_reports'] + [f'{cmd} -file engineering_reports/{name}.rpt' for cmd,name in [('report_timing_summary -report_unconstrained','timing_summary'),('report_utilization -hierarchical','utilization'),('report_drc','drc'),('report_methodology','methodology'),('report_power','power'),('report_cdc','cdc'),('report_route_status','route_status')]])

def psquote(s):
    return "'" + str(s).replace("'", "''") + "'"

def test_command(port, data, hardware=True, recordings=True):
    return 'python -m scripts.test_gui_system' + (' --hardware --port '+psquote(port) if hardware else '') + (' --data-root '+psquote(data or DEFAULT_DATASET)+' --require-recordings' if recordings else '')

def licence():
    with ui.dialog() as dialog, ui.card().classes('w-full max-w-3xl'):
        ui.label('Licence and attribution').classes('text-xl font-bold')
        ui.label('Project code: MIT License · Developed by Dr Mohammad Samie')
        path=ROOT/'LICENSE'
        ui.label(path.read_text(encoding='utf-8') if path.is_file() else 'The project LICENSE file is missing from this checkout; download the complete current repository.').style('white-space:pre-wrap;overflow-wrap:anywhere;max-height:50vh;overflow:auto')
        ui.link('GitHub repository licence',REPO+'/blob/main/LICENSE',new_tab=True)
        ui.link('Paderborn dataset terms (separate from project licence)',DATA,new_tab=True)
        ui.link('Reusable accelerator IP repository','https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator',new_tab=True)
        ui.link('Related FPGA Edge AI Inference Accelerator repository',EDGE_AI,new_tab=True)
        ui.button('Close',on_click=dialog.close)
    dialog.open()

def render(back):
    ui.label('FPGA deployment & verification').classes('text-2xl font-bold')
    ui.label('Installation, deployment and complete system verification').classes('text-gray-600')
    ui.label('Project directory: the folder extracted from FPGA-Bearing-Condition-Monitoring-main.zip (this running copy)').style('overflow-wrap:anywhere')
    def command(value):
        with ui.row().classes('w-full items-start no-wrap'):
            ui.label(value).style('white-space:pre-wrap;overflow-wrap:anywhere;background:#edf3f8;padding:12px;flex:1;min-width:0;font-family:monospace')
            ui.button('Copy',icon='content_copy',on_click=lambda:ui.clipboard.write(value)).props('flat no-caps')
    def section(title,body):
        ui.label(title).classes('text-xl font-bold'); ui.markdown(body).classes('w-full')
    with ui.card().classes('w-full'):
        section('Dataset preparation (optional)','Download compatible bearing recordings from the university website below or another suitable source. For convenience, store them in `data/` inside the extracted project folder, or keep them anywhere on your computer. In the Main workspace, select Recorded mode and use **Open / replace MAT recording** to select a compatible recording from its location. For Paderborn MAT recordings, retain specimen folders (K001, KA01, etc.) for batch verification. Other formats may require conversion. Raw datasets are not bundled and are not covered by this project’s MIT licence; follow the dataset provider’s terms.')
        ui.link('Official Paderborn downloads and terms',DATA,new_tab=True)
        ui.link('Related FPGA Edge AI Inference Accelerator (separate repository)',EDGE_AI,new_tab=True)
    with ui.card().classes('w-full'):
        section('FPGA build & implementation','Reference board: Digilent Arty A7-35T (Artix-7 XC7A35TICSG324-1L), Vivado 2025.2.1. All published FPGA implementation metrics are baseline guidance for this board, not live measurements or portable guarantees. Other boards require compatible firmware/UART protocol, adapted pin and clock constraints, and fresh implementation, timing, resource, power and hardware verification using the appropriate CAD tools. In Vivado Tcl Console opened at the project root, execute each stage in order. Stop on simulation failures or build errors. Review WNS/WHS ≥ 0, TNS/THS = 0, routing and DRC errors = 0; review all warnings.')
        command(BUILD)
        command(REPORTS)
        command('launch_runs impl_1 -to_step write_bitstream -jobs 4\nwait_on_run impl_1')
    with ui.card().classes('w-full'):
        section('FPGA programming & connection','Open Hardware Manager → Open Target → Auto Connect → Program Device. Select `build/integrated/bearing.runs/impl_1/bearing_top.bit`. In the Main workspace, use Discover ports and Connect FPGA to establish the hardware connection. Expected firmware ID: `0x00140001`.')
    with ui.card().classes('w-full'):
        section('Optional engineering regression tests','These tests are optional and are not needed to open the application. Copy commands into a separate terminal at the project root. Stop the GUI server with Ctrl+C in its launcher terminal before running a hardware system test to release the serial port. Restart using the launcher afterwards. The test exercises server-side GUI handlers, not a visible browser.')
        ui.label('Activate the launcher environment in your test terminal first (choose your operating system):')
        command(r'.\.venv\Scripts\Activate.ps1  # Windows PowerShell')
        command('source .venv/bin/activate  # Linux')
        command('python -m pytest -q')
        command('bash scripts/test_reliability.sh  # WSL')
        ui.label('Select the verification options below. Clear Use physical FPGA for software-only testing; clear Require recorded data if no compatible recordings are available. The command updates automatically. When running hardware tests, replace the example COM3 with the actual FPGA serial port (for example /dev/ttyUSB1 on Linux). If recordings are stored elsewhere, replace data/ with their directory in the copied command. Software-only or dataset-free checks do not establish full hardware or recorded-data acceptance.')
        hardware=ui.checkbox('Use physical FPGA',value=False); recordings=ui.checkbox('Require recorded data',value=False)
        @ui.refreshable
        def generated(): command(test_command('COM3',DEFAULT_DATASET,hardware.value,recordings.value))
        generated()
        for control in (hardware,recordings): control.on_value_change(lambda _:generated.refresh())
    with ui.card().classes('w-full'):
        section('Verification results & acceptance criteria','Reports appear inside this project folder, under `engineering_reports/system_*`. Full hardware suite target: 16 PASS, 0 FAIL, 0 SKIP. Exact Python–FPGA agreement is not diagnostic accuracy. Review missed-damage cases separately. Import the generated summary.json to display the actual test results below; this is optional and does not run tests or certify acceptance.')
        summary=ui.label('No report selected').style('white-space:pre-wrap;overflow-wrap:anywhere')
        async def imported(e):
            try:
                obj=json.loads(await e.file.text()); counts=obj['counts']; summary.set_text(f"Imported report · {obj['mode']} · PASS {counts['PASS']} / FAIL {counts['FAIL']} / SKIP {counts['SKIP']}\n"+'\n'.join(f"{t['status']} · {t['test']}" for t in obj['tests']))
            except Exception: summary.set_text('Invalid system summary JSON')
        ui.upload(label='Import summary.json',on_upload=imported,auto_upload=True).props('accept=.json').classes('w-full')

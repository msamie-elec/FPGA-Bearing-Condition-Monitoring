from pathlib import Path
from bearing import project_setup as setup


def test_default_and_copy_command(tmp_path, monkeypatch):
    root = tmp_path / 'arbitrary extracted folder'
    root.mkdir()
    monkeypatch.setattr(setup, 'ROOT', root)
    monkeypatch.chdir(tmp_path)
    assert setup.DEFAULT_DATASET == 'data/'
    assert setup.dataset_path('data/') == root / 'data'
    assert setup.dataset_path('') == root / 'data'
    assert setup.dataset_path(str(tmp_path)) == tmp_path
    command = setup.test_command('COM3', setup.DEFAULT_DATASET)
    assert "--data-root 'data/'" in command
    assert str(root) not in command
    assert '--data-root' not in setup.test_command('COM3', 'data/', recordings=False)


def test_setup_is_instructional(monkeypatch):
    import inspect
    source = inspect.getsource(setup.render)
    assert 'ui.input(' not in source
    assert 'Check dataset' not in source
    assert 'Open / replace MAT recording' in source
    assert 'Discover ports' in source
    assert 'replace the example COM3' in source


def test_launcher_and_fpga_navigation():
    root = Path(__file__).resolve().parents[1]
    gui = (root / 'bearing/web_monitor.py').read_text()
    assert "ui.button('Project Setup'" not in gui
    assert 'fpga_guide.render()' in gui
    assert 'py -m bearing.web_monitor' not in (root / 'bearing/project_setup.py').read_text()
    for name in ('START_GUI.bat', 'START_GUI.sh'):
        assert 'scripts.launch_gui' in (root / name).read_text()
    assert (root / 'docs/evidence/arty_a7_2026-12-02/timing_summary.rpt').is_file()

"""Release rule: the workstation credit is not in the masthead."""
from pathlib import Path


def test_credit_is_bottom_center_in_main_workspace_only():
    text = (Path(__file__).parents[1] / 'bearing/web_monitor.py').read_text(encoding='utf-8')
    credit = "ui.label('Developed by Dr Mohammad Samie')"
    assert text.count(credit) == 1
    head, tail = text.split("with ui.column().classes('shell')", 1)
    assert credit not in head
    assert tail.index("status=ui.label('Ready") < tail.index(credit)
    assert tail.index(credit) < tail.index("with ui.column().classes('w-full') as overview_page")
    assert "classes('w-full text-center')" in tail

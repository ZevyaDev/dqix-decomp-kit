import importlib.util, os

_spec = importlib.util.spec_from_file_location("scoutn_keyboard", os.path.join(os.path.dirname(__file__), "scoutn_keyboard.py"))
_kb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_kb)
START = _kb.START


def play(F):
    _kb.to_title(F)
    _kb.delete_log(F)
    _kb.to_name(F)
    for x, y in ((36, 104), (36, 104), (36, 120), (36, 120), (61, 144), (36, 144)):
        _kb.touch(F, x, y)

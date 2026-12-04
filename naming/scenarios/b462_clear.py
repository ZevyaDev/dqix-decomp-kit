import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b462_records", os.path.join(os.path.dirname(__file__), "b462_records.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

START = R.START


def play(F):
    R.TAG = "clear"
    R.STEPS = [
        ("Down", 30, None),
        ("Down", 30, None),
        ("Down", 30, None),
        ("Down", 30, None),
        ("Down", 30, None),
        ("Down", 30, None),
        ("Down", 30, None),
        ("A", 3, "c1_00"),
        (None, 6, "c1_01"),
        (None, 6, "c1_02"),
        (None, 6, "c1_03"),
        (None, 6, "c1_04"),
        (None, 6, "c1_05"),
        (None, 6, "c1_06"),
        (None, 6, "c1_07"),
        (None, 6, "c1_08"),
        (None, 6, "c1_09"),
        (None, 6, "c1_10"),
        (None, 6, "c1_11"),
        (None, 6, "c1_12"),
        (None, 6, "c1_13"),
        (None, 6, "c1_14"),
        (None, 6, "c1_15"),
        (None, 300, "c1_end"),
        ("B", 400, "back"),
        ("Up", 30, None),
        ("A", 300, "pals"),
        ("B", 400, "back2"),
        ("Down", 30, None),
        ("A", 3, "c2_00"),
        (None, 6, "c2_01"),
        (None, 6, "c2_02"),
        (None, 6, "c2_03"),
        (None, 6, "c2_04"),
        (None, 6, "c2_05"),
        (None, 6, "c2_06"),
        (None, 6, "c2_07"),
        (None, 6, "c2_08"),
        (None, 6, "c2_09"),
        (None, 6, "c2_10"),
        (None, 6, "c2_11"),
        (None, 6, "c2_12"),
        (None, 6, "c2_13"),
        (None, 6, "c2_14"),
        (None, 6, "c2_15"),
        (None, 300, "c2_end"),
        ("B", 400, "back3"),
        ("B", 300, "closed"),
    ]
    R.play(F)

import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b13O1_wfc", os.path.join(os.path.dirname(__file__), "b13O1_wfc.py"))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

START = base.START


def play(F):
    import dqix_flows
    T = dqix_flows.T
    run = base.run_name("bad")
    out = []
    try:
        F.run(T["power_on_to_title"])
        F.hold(0, ["Start"], 4)
        F.run(T["title_start_to_log_list"])
        F.hold(0, ["A"], 4)
        F.run(T["title_start_to_log_list"])
        for _ in range(2):
            F.hold(0, ["Down"], 3)
            F.run(T["menu_cursor_step"])
        F.hold(0, ["A"], 3)
        base.step(F, out, 900)
        base.tap(F, out, 90, 100, "Nintendo Wi-Fi Connection Settings button", 300)
        base.press(F, out, "A", "Connection 1", 300)
        base.snap(F, run, "settings")
        base.tap(F, out, 220, 67, "SSID Edit", 300)
        base.tap(F, out, 40, 112, "key q", 30)
        base.tap(F, out, 192, 179, "OK", 300)
        base.snap(F, run, "ssid_question")
        base.press(F, out, "A", "settings are correct", 300)
        base.snap(F, run, "ssid_saved")
        base.tap(F, out, 190, 36, "Test Connection", 60)
        base.snap(F, run, "test_start")
        for i in range(10):
            base.step(F, out, 180)
            base.snap(F, run, f"test{i}")
        base.press(F, out, "A", "test result", 300)
        base.snap(F, run, "end")
    finally:
        os.makedirs(base.OUT, exist_ok=True)
        with open(os.path.join(base.OUT, f"{run}.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")

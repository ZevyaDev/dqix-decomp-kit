import importlib.util
import os

import dqix_flows

_spec = importlib.util.spec_from_file_location("scoutm_medal", os.path.join(os.path.dirname(__file__), "scoutm_medal.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

START = {"save": "saves/dq9ds_ayla.sav"}
T = dqix_flows.T


def decline_deleting_the_log(F):
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"] + 60)
    M.taps(F, 30, "Down", "Down")
    M.tap(F, "A", 90)
    M.tap(F, "B", 90)


def continue_into_church(F):
    M.tap(F, "Up", 30)
    M.tap(F, "A", T["title_start_to_log_list"])
    M.tap(F, "A", T["log_select_to_field"])
    F.run(300)
    F.close(0)
    dqix_flows.leave_church(F, 0)
    F.run(200)


def zoom_to_dourbridge(F):
    M.tap(F, "X", 60)
    M.tap(F, "Right", 30)
    M.taps(F, 90, "A", "A", "A")
    M.tap(F, "Right", 40)
    M.tap(F, "Down", 30)
    M.tap(F, "A", 90)
    M.tap(F, "A", 600)
    M.arrive(F, 20009)
    M.walk_turned_camera(F, 4, 27)
    F.run(300)
    M.arrive(F, 1800)


def hand_in_medals(F):
    for key in ("Left", "Down"):
        F.hold(0, [key], 3)
        F.run(6)
        M.tap(F, "A", 150)
    M.taps(F, 150, *["A"] * 10)
    M.taps(F, 150, *["B"] * 4)


def quick_save_then_cancel(F):
    M.tap(F, "X", 60)
    M.taps(F, 30, "Down", "Down", "Right")
    M.tap(F, "A", 90)
    M.tap(F, "Up", 20)
    M.tap(F, "A", 150)
    M.tap(F, "A", 400)
    F.run(900)
    M.taps(F, 300, "Start", "Start")
    F.run(200)
    M.tap(F, "A", 300)
    M.tap(F, "Down", 30)
    M.tap(F, "A", 300)


def play(F):
    decline_deleting_the_log(F)
    continue_into_church(F)
    zoom_to_dourbridge(F)
    M.walk_to_captain(F)
    hand_in_medals(F)
    quick_save_then_cancel(F)

import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601H_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601H_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

M = L.load("O2_maps")
START = M.START
SCREEN = 0x02171010
SORT = 0x02163C40
GRID_INPUT = 0x021F8E1C


def sort(con, regs):
    screen = L.u32(con, SCREEN)
    if L.in_ram(screen):
        yield "sort entry +18fe", f"{L.u8(con, screen + 0x18FE)} lr {regs['lr']:#x} at {con.frames}", ""


def grid(con, regs):
    yield f"grid {regs['r0']:#x} id {L.u8(con, regs['r0'] + 6):#x} +61", L.u8(con, regs["r0"] + 0x61), ""


def actions(F):
    F.run(30)
    M.press(F, "X", 40)
    M.press(F, "A", 60)
    M.press(F, "Down", 15)
    M.press(F, "Down", 15)
    M.press(F, "A", 300)
    M.press(F, "Select", 120)
    M.press(F, "Select", 120)
    M.press(F, "Right", 90)
    M.press(F, "A", 200)
    M.press(F, "A", 200)
    for _ in range(3):
        M.press(F, "B", 80)


def play(F):
    L.watch(F, actions, "maps", {SORT: sort, GRID_INPUT: grid})

import importlib.util
import os
import shutil
import struct
import tempfile

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
PLAY = kitpaths.PLAY
SCENE = 0x02391A50
SCENE_STEP = SCENE + 0xEAC
SCENE_BATTLE = SCENE + 0x29C
COMMAND_INPUT_STEPS = (4, 0xE)
UI = SCENE + 0x3760
UI_FLAGS = UI + 0x1D72
UI_STACK = UI + 0x1D60
SELECTED = UI + 0x17C
PANEL_ORDER = UI + 0x6C
PANELS = UI + 0x958
PANEL_SIZE = 0x448
SHOWN = 0x445


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u8(con, addr):
    return con.read(addr, 1)[0]


def u32(con, addr):
    return struct.unpack("<I", con.read(addr, 4))[0]


class Log:
    def __init__(self, name):
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "Q", name))
        os.makedirs(self.out, exist_ok=True)

    def write(self, line):
        with open(os.path.join(self.out, "run.log"), "a") as fh:
            fh.write(line + "\n")

    def shot(self, con, tag):
        from PIL import Image
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{con.frames}_{tag}.png"))

    def panels(self, con, tag, shot=True):
        stack = bytes(con.read(UI_STACK, 9))
        line = [f"f{con.frames} {tag}: scene step {u8(con, SCENE_STEP)} selected {struct.unpack('<i', con.read(SELECTED, 4))[0]} "
                f"windows {list(stack[:stack[8] + 1])} uiflags {struct.unpack('<H', con.read(UI_FLAGS, 2))[0]:#x} "
                f"order {list(con.read(PANEL_ORDER, 4))}"]
        for i in range(4):
            raw = bytes(con.read(PANELS + i * PANEL_SIZE, PANEL_SIZE))
            line.append(f"  panel{i} member {struct.unpack_from('<i', raw, 0x4C)[0]} stack {list(raw[0x10:0x18])} top {raw[0x18]} "
                        f"commandType {raw[0x1C]} flags {raw[0x24]:#x} +0x87 {raw[0x87]} +0x445 {raw[SHOWN]} "
                        f"y {struct.unpack_from('<i', raw, 0x48)[0]}")
        self.write("\n".join(line))
        if shot:
            self.shot(con, tag)


class Partner:
    def __init__(self, F, role):
        self.F, self.role = F, role

    def __enter__(self):
        from melonds_mcp.native import Console
        self.work = tempfile.mkdtemp(prefix="dyn_partner_")
        self.con = Console(nickname="NamingPartner")
        save = os.path.join(self.work, f"{self.role}.sav")
        shutil.copyfile(os.path.join(PLAY, "states", f"{self.role}.sav"), save)
        self.con.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        self.con.load_state(os.path.join(PLAY, "states", f"mp_joined.{0 if self.role == 'host' else 1}.mst"))
        self.F.cons.append(self.con)
        return self.con

    def __exit__(self, *failure):
        if self.con in self.F.cons:
            self.F.cons.remove(self.con)
        self.con.close()
        shutil.rmtree(self.work, ignore_errors=True)

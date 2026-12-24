import importlib.util
import os
import struct

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
L = load("b600F_lib")

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
GAME_STATE = 0x020F33D8
PARTY_MEMBERS = GAME_STATE + 0x2A04 + 0xF78
WIPED_OUT = GAME_STATE + 0x5729
ZONE = 0x020FB3F0
TASK_POINTER = 0x022A6C28 + 0x3B0C
TASK_TYPE = 0x1A
FIGHTING = 3
ROUNDS = 14
ROUTE = [
    (["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), (None, 150),
    (["Down"], 16), (["Right"], 94), (["Down"], 150), (None, 150),
    (["Down"], 180), (["Left"], 180), (["Down", "Left"], 30),
]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


class Run:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "R", "giveup"))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = None
        self.step = F.run
        F.run = self.run

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def u16(self, addr):
        return struct.unpack("<H", bytes(self.con.read(addr, 2)))[0]

    def note(self, text):
        self.fh.write(f"f{self.con.frames} {text}\n")
        self.fh.flush()

    def shot(self, tag):
        from PIL import Image
        name = f"f{self.con.frames:05d}_{tag}.png"
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        self.note(f"shot {name} [{self.values()}]")

    def task(self):
        node = self.u32(TASK_POINTER)
        if not ram(node):
            return None
        raw = bytes(self.con.read(node, 0x68))
        if raw[0] != TASK_TYPE:
            return None
        return {"node": node, "finished": raw[1], "queued": raw[2], "step": struct.unpack_from("<i", raw, 0x14)[0],
                "entry": struct.unpack_from("<h", raw, 0x4C)[0], "+64": struct.unpack_from("<i", raw, 0x64)[0]}

    def member(self, index):
        return self.u32(GAME_STATE + 8 + 4 * index)

    def party(self):
        raw = bytes(self.con.read(PARTY_MEMBERS, 5))
        return list(raw[:min(raw[4], 4)])

    def field_status(self, index):
        record = self.u32(self.member(index) + 0x130)
        return f"{index}:flags {self.u32(record):#x} HP {self.u16(record + 4)}" if ram(record) else f"{index}:-"

    def values(self):
        task = self.task()
        task = "none" if task is None else " ".join(f"{k} {v:#x}" if k == "node" else f"{k} {v}" for k, v in task.items())
        zone = self.u16(ZONE)
        return (f"task {task} | own party {self.party()} {' '.join(self.field_status(i) for i in range(4) if ram(self.member(i)))} "
                f"wipedOut {self.con.read(WIPED_OUT, 1)[0]} zone {zone} battle {self.con.read(B.BATTLE, 1)[0]}")

    def run(self, frames):
        result = None
        while frames > 0:
            result = self.step(min(2, frames))
            frames -= 2
            now = self.values()
            if now != self.last:
                self.last = now
                self.note(now)
        return result

    def press(self, key, wait):
        self.note(f"press {key}")
        self.F.hold(0, [key], 3)
        self.run(wait)

    def fighting(self):
        return self.con.read(B.BATTLE, 1)[0] == FIGHTING

    def alive(self):
        return [i for i in self.party() if not self.u32(self.u32(self.member(i) + 0x138) + 0x14) & 1]

    def weaken(self):
        for index in self.alive():
            stats = self.u32(self.member(index) + 0x138)
            hp, defence = self.u16(stats), self.u16(stats + 0xA)
            if hp > 1 or defence:
                self.con.write(stats, struct.pack("<H", 1))
                self.con.write(stats + 0xA, struct.pack("<H", 0))
                self.note(f"memory write: member {index} battle stats {stats:#x} HP {hp} -> 1, defence {defence} -> 0")

    def fall(self):
        F = self.F
        B.wait(F, "menu", lambda: B.hand(F) is not None, 1500)
        for turn in range(ROUNDS):
            self.weaken()
            self.shot(f"round{turn:02d}")
            alive = self.alive()
            self.note(f"round {turn} alive {alive}")
            B.choose(F)
            for index in alive:
                B.choose(F, ("Down", 2), last=index == alive[-1])
            for _ in range(0, 3000, 4):
                self.weaken()
                if not self.alive() or B.round_over(F):
                    break
                F.run(4)
            if B.finished(F) or not self.alive():
                break
        self.shot("last_round")
        self.note(f"alive {self.alive()}")
        for n in range(60):
            if self.con.read(B.BATTLE, 1)[0] == 0:
                break
            self.press("A", 30)
            if n % 4 == 0:
                self.shot(f"battle_end{n:02d}")

    def menu(self):
        for _ in range(100):
            task = self.task()
            if task and task["queued"] and task["step"] >= 5:
                break
            self.run(10)
        self.run(60)
        self.shot("menu_first_entry")
        self.press("Down", 40)
        self.shot("menu_second_entry")
        self.press("A", 6)
        self.shot("second_entry_chosen")
        for n in range(12):
            self.run(60)
            self.shot(f"after{n:02d}")


def play(F):
    guest = L.Partner(F, "guest.sav", "mp_joined.1.mst")
    R = Run(F)
    try:
        F.run(30)
        for keys, frames in ROUTE:
            F.hold(0, keys, frames) if keys else F.run(frames)
        for _ in range(12):
            if R.fighting():
                break
            F.hold(0, ["Left"], 24)
        R.shot("met" if R.fighting() else "no_monster")
        if R.fighting():
            R.fall()
            R.shot("battle_over")
            R.menu()
        R.shot("end")
    finally:
        F.run = R.step
        guest.close()

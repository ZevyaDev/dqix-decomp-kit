import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = load("b444_fldalert")


class Seeker(A.Logged):
    def __init__(self, F, log, ids):
        super().__init__(F, log)
        self.ids = ids

    def goal(self):
        everyone = self.monsters
        con = self.F.cons[0]
        self.monsters = {i: m for i, m in everyone.items()
                         if struct.unpack("<H", con.read(m[0] + 2, 2))[0] in self.ids}
        best = super().goal()
        self.monsters = everyone
        return best

    def states(self):
        return {m[1] for m in self.monsters.values()}

    def note(self, text):
        x, z = self.leader()
        self.log.write(f"f{self.F.cons[0].frames} {text} leader ({x:.2f}, {z:.2f}) battle {self.battle()}\n")
        self.log.flush()
        A.shot(self.F.cons[0], f"f{self.F.cons[0].frames}_{text.replace(' ', '_')}.png")

    def seek(self, wanted, steps, after):
        for i in range(steps):
            if self.battle():
                self.note("battle")
                return
            if wanted in self.states():
                self.note(f"state {wanted}")
                self.run(after)
                return
            best = self.goal()
            if best is None or self.alerted():
                self.run(2)
            else:
                self.step_to(*best[2])
            if i % 500 == 0:
                self.note(f"step {i}")


def open_log(tag):
    A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "A", tag))
    os.makedirs(A.OUT, exist_ok=True)
    return open(os.path.join(A.OUT, "run.log"), "w", encoding="utf-8")

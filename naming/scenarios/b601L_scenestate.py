import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = 0x02391A50
OFFSETS = (0x55D8, 0x5951, 0x6E4B, 0x6E4E, 0x6EFC, 0x6EFE, 0x6F01, 0x6FD4, 0x6FD5, 0x6FD6, 0x6FD8, 0x6FE8, 0x6FF8, 0x6FF9, 0x7747)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = load(os.environ.get("B601L_BASE", "b13S_status"))
START = BASE.START


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "L", "scenestate"))
    os.makedirs(out, exist_ok=True)
    con, plain, last = F.cons[0], F.run, {}
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            for _ in range(frames):
                result = plain(1)
                if not con.read(BASE.B.BATTLE, 1)[0]:
                    continue
                lines = []
                values = {f"+{off:#x}": con.read(SCENE + off, 1)[0] for off in OFFSETS}
                battle = int.from_bytes(con.read(SCENE + 0x29C, 4), "little")
                extra = int.from_bytes(con.read(SCENE + 0x770C, 4), "little")
                action = extra or battle + 0x821C + values["+0x55d8"] * 0x28
                if 0x02000000 <= action < 0x023FFFF0:
                    values["action id"] = int.from_bytes(con.read(action, 4), "little")
                    values["action +0xb"] = con.read(action + 0xB, 1)[0]
                for name, now in values.items():
                    if now != last.get(name):
                        lines.append(f"{name} {last.get(name)} -> {now}")
                        last[name] = now
                if lines:
                    log.write(f"f{con.frames} " + " | ".join(lines) + "\n")
                    log.flush()
            return result

        F.run = run
        try:
            BASE.play(F)
        finally:
            F.run = plain

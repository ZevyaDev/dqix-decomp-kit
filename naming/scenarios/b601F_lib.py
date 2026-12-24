import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play(F, base, tag, reads, active=lambda con: True):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "F", tag))
    os.makedirs(out, exist_ok=True)
    con, plain, last = F.cons[0], F.run, {}
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            for _ in range(frames):
                result = plain(1)
                if not active(con):
                    continue
                lines = []
                for name, addr, size in reads:
                    now = int.from_bytes(bytes(con.read(addr, size)), "little")
                    if now != last.get(name):
                        lines.append(f"{name} {last.get(name)} -> {now}")
                        last[name] = now
                if lines:
                    log.write(f"f{con.frames} " + " | ".join(lines) + "\n")
                    log.flush()
            return result

        F.run = run
        try:
            base.play(F)
        finally:
            F.run = plain

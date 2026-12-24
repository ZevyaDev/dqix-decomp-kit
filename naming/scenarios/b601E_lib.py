import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play(F, base, tag, reads, extra=None, step=2):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "E", tag))
    os.makedirs(out, exist_ok=True)
    con, plain, last = F.cons[0], F.run, {}
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            while frames > 0:
                stride = step(last) if callable(step) else step
                result = plain(min(frames, stride))
                frames -= stride
                lines = []
                for name, addr, size in reads:
                    now = int.from_bytes(bytes(con.read(addr, size)), "little")
                    if now != last.get(name):
                        lines.append(f"{name} {last.get(name)} -> {now:#x}")
                        last[name] = now
                if extra:
                    lines += extra(con, last)
                if lines:
                    log.write(f"f{con.frames} " + " | ".join(lines) + "\n")
                    log.flush()
            return result

        F.run = run
        try:
            base.play(F)
        finally:
            F.run = plain

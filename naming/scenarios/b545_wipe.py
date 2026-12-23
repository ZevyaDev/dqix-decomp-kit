import importlib.util
import os

import kitpaths

spec = importlib.util.spec_from_file_location("b465_wipe", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b465_wipe.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
M.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b545", "wipe"))
START = M.START
play = M.play

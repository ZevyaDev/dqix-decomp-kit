"""b11M6_buffs with a healing plan: Kheg, Garrek and Natalia defend while Melanie casts the first
spell of her first spell page (Heal) for two rounds."""
import importlib.util
import os

os.environ["B11M6_SET"] = "heal"
_spec = importlib.util.spec_from_file_location("b11M6_buffs", os.path.join(os.path.dirname(__file__), "b11M6_buffs.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
M.PLANS["heal"] = [[("defend",), ("defend",), ("defend",), ("spell", 1, 0)]] * 2

START = M.START
play = M.play

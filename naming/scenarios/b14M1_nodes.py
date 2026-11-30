import importlib.util
import math
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M1", "nodes"))
GRAPH = 0x020FDD5C
HERO_POSITION = 0x022BBC20


def play(F):
    con = F.cons[0]
    B.play(F)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "graph.log"), "w", encoding="utf-8", newline="\n") as log:
        capacity, link_capacity, count, link_count, nodes = struct.unpack("<BBBBI", con.read(GRAPH, 8))
        log.write(f"f{con.frames} graph {GRAPH:08x} capacity {capacity} linkCapacity {link_capacity} "
                  f"count {count} linkCount {link_count} nodes {nodes:08x}\n")
        table = []
        for i in range(count):
            raw = con.read(nodes + i * 0x10, 0x10)
            node_id, links = raw[0], raw[2]
            x, y, z = struct.unpack("<3h", raw[4:10])
            table.append((i, node_id, x, y, z))
            log.write(f"  node {i} at {nodes + i * 0x10:08x} id {node_id} links {links} position ({x}, {y}, {z})\n")
        hero = struct.unpack("<3i", con.read(HERO_POSITION, 12))
        log.write(f"hero position {hero}\n")
        for label, point in (("hero now", hero), ("probe f1974 r1", (-244897, 1210, 6069))):
            ranked = sorted(table, key=lambda n: math.dist(point, (n[2] << 12, n[3] << 12, n[4] << 12)))
            best = ranked[:3]
            log.write(f"{label} {point}: nearest " + ", ".join(
                f"index {n[0]} id {n[1]} dist {math.dist(point, (n[2] << 12, n[3] << 12, n[4] << 12)) / 4096:.2f}"
                for n in best) + "\n")

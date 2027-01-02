import heapq, math, os, struct
ZONE = 34583536
CELL = 0.25
RADIUS = 0.35
SPHERE = 0.5
STEP = 0.6
HEAD = 1.8
VERSION = 3

def is_door(e):
    return e['cells'] <= 8 and any(e['pos']) and any((abs(n[1]) < 0.5 for _, n in e['tris']))

def triangles(stub, with_doors=False):
    return [t for e in elements(stub) if not e['flags'] & 5 and (not e['hiddenParent']) and (with_doors or not is_door(e)) for t in e['tris']]

def doors(stub):
    out = []
    for i, e in enumerate(elements(stub)):
        walls = [(pts, n) for pts, n in e['tris'] if abs(n[1]) < 0.5]
        if e['cells'] > 8 or not walls or (not any(e['pos'])):
            continue
        pts = [p for t, _ in walls for p in t]
        cx, cy, cz = (sum((p[j] for p in pts)) / len(pts) for j in range(3))
        nx, _, nz = max(walls, key=lambda t: abs(t[1][0]) + abs(t[1][2]))[1]
        out.append({'index': i, 'flags': e['flags'], 'centre': (cx, cy, cz), 'normal': (nx, nz)})
    return out

def doorways(stub):
    out = []
    for d in doors(stub):
        mate = next((o for o in out if o['normal'] == d['normal'] and math.dist(o['centre'], d['centre']) < 1.2), None)
        if mate:
            mate['indices'].append(d['index'])
            n = len(mate['indices'])
            mate['centre'] = tuple(((m * (n - 1) + c) / n for m, c in zip(mate['centre'], d['centre'])))
        else:
            out.append({'indices': [d['index']], 'centre': d['centre'], 'normal': d['normal']})
    return out

def rom_triangles(code):
    import kitpaths
    files = narc_names(read_file(os.path.join(kitpaths.REPO, 'extract', 'usa', 'files', 'data', 'map', f'{code}.amdj')))
    name = next((n for n in files if n.endswith('00.col2')))
    f = lz77(files[name])
    shift, npoly, poff = (struct.unpack_from('<i', f, 4)[0], struct.unpack_from('<I', f, 20)[0], struct.unpack_from('<I', f, 36)[0])
    sc = (1 << shift) / 4096
    out = []
    for k in range(npoly):
        v = struct.unpack_from('<12h', f, poff + 28 * k)
        out.append(([tuple((v[p * 3 + j] * sc for j in range(3))) for p in range(3)], (v[9] / 4096, v[10] / 4096, v[11] / 4096)))
    return out

def elements(stub):
    w = stub.word
    arr, n = (w(ZONE + 2084), w(ZONE + 2092))
    out = []
    for i in range(n):
        node = w(arr + 4 * i)
        flags = struct.unpack('<H', stub.read(node + 2, 2))[0]
        res = w(node + 36)
        hidden, parent = (False, w(node + 40))
        while parent:
            hidden |= bool(struct.unpack('<H', stub.read(parent + 2, 2))[0] & 4)
            parent = w(parent + 40)
        e = {'flags': flags, 'tris': [], 'cells': 0, 'pos': (0, 0, 0), 'hiddenParent': hidden}
        out.append(e)
        if not res:
            continue
        pos = struct.unpack('<3i', stub.read(node + 8, 12))
        e['pos'] = tuple((p / 4096 for p in pos))
        mesh = w(res + 4)
        hdr, polys, counts, starts, idx = struct.unpack('<5I', stub.read(mesh, 20))
        origin = struct.unpack('<3i', stub.read(mesh + 48, 12))
        ncell = w(mesh + 72)
        e['cells'] = ncell
        shift = struct.unpack('<i', stub.read(hdr + 4, 4))[0]
        c = stub.read(counts, ncell)
        st = struct.unpack(f'<{ncell}H', stub.read(starts, 2 * ncell))
        m = max((st[k] + c[k] for k in range(ncell)))
        npoly = max(struct.unpack(f'<{m}H', stub.read(idx, 2 * m))) + 1
        raw = stub.read(polys, npoly * 28)
        sc = (1 << shift) / 4096
        base = [(pos[j] + origin[j]) / 4096 for j in range(3)]
        for k in range(npoly):
            v = struct.unpack('<12h', raw[k * 28:k * 28 + 24])
            pts = [tuple((base[j] + v[p * 3 + j] * sc for j in range(3))) for p in range(3)]
            e['tris'].append((pts, (v[9] / 4096, v[10] / 4096, v[11] / 4096)))
    return out
NEAR_COST = 2.0
NEAR = 3

class Grid:

    def __init__(self, tris):
        self.levels = {}
        walls = []
        for pts, n in tris:
            if n[1] > 0.5:
                self._raster(pts)
            elif abs(n[1]) < 0.5:
                (xa, ya, za), (xb, yb, zb), (xc, yc, zc) = pts
                cand = [(xa, za), (xb, zb), (xc, zc)]
                p, q = max(((a, b) for a in cand for b in cand), key=lambda ab: math.dist(ab[0], ab[1]))
                walls.append((p, q, min(ya, yb, yc), max(ya, yb, yc)))
        self.walls = walls
        self.blocked = set()
        for p, q, lo, hi in walls:
            self._block_segment(p, q, lo, hi, self.blocked)
        self.extra = set()
        self.near = self._near_walls()

    def add_obstacles(self, obstacles, boxes=()):
        self.extra = set()
        for x, z, r in obstacles:
            self._block_segment((x, z), (x, z), -1000000000.0, 1000000000.0, self.extra, r)
        for x0, z0, x1, z1, lo, hi in boxes:
            for ix in range(math.floor(x0 / CELL), math.ceil(x1 / CELL) + 1):
                for iz in range(math.floor(z0 / CELL), math.ceil(z1 / CELL) + 1):
                    for k, h in enumerate(self.levels.get((ix, iz), ())):
                        if lo - SPHERE <= h <= hi:
                            self.extra.add((ix, iz, k))

    def _raster(self, pts):
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts
        det = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
        if abs(det) < 1e-09:
            return
        for ix in range(math.floor(min(x0, x1, x2) / CELL), math.ceil(max(x0, x1, x2) / CELL) + 1):
            for iz in range(math.floor(min(z0, z1, z2) / CELL), math.ceil(max(z0, z1, z2) / CELL) + 1):
                x, z = (ix * CELL, iz * CELL)
                a = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / det
                b = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / det
                c = 1 - a - b
                if min(a, b, c) < -0.02:
                    continue
                y = a * y0 + b * y1 + c * y2
                hs = self.levels.setdefault((ix, iz), [])
                if all((abs(h - y) > 0.3 for h in hs)):
                    hs.append(y)

    def _block_segment(self, p, q, lo, hi, into, r=RADIUS):
        (px, pz), (qx, qz) = (p, q)
        dx, dz = (qx - px, qz - pz)
        L2 = dx * dx + dz * dz
        for ix in range(math.floor((min(px, qx) - r) / CELL), math.ceil((max(px, qx) + r) / CELL) + 1):
            for iz in range(math.floor((min(pz, qz) - r) / CELL), math.ceil((max(pz, qz) + r) / CELL) + 1):
                hs = self.levels.get((ix, iz))
                if not hs:
                    continue
                x, z = (ix * CELL, iz * CELL)
                t = 0 if L2 == 0 else max(0, min(1, ((x - px) * dx + (z - pz) * dz) / L2))
                d = math.hypot(x - px - t * dx, z - pz - t * dz)
                for k, h in enumerate(hs):
                    if hi <= h + STEP:
                        continue
                    off = max(0.0, lo - (h + SPHERE), h + SPHERE - hi)
                    if off < SPHERE and d < min(r, math.sqrt(SPHERE * SPHERE - off * off)):
                        into.add((ix, iz, k))

    def _near_walls(self):
        near = set()
        seeds = set()
        for (ix, iz), hs in self.levels.items():
            for k, h in enumerate(hs):
                if (ix, iz, k) in self.blocked:
                    seeds.add((ix, iz, h))
                    continue
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if not any((abs(h2 - h) <= STEP for h2 in self.levels.get((ix + dx, iz + dz), ()))):
                        seeds.add((ix, iz, h))
                        break
        for ix, iz, h in seeds:
            for dx in range(-NEAR, NEAR + 1):
                for dz in range(-NEAR, NEAR + 1):
                    for k, h2 in enumerate(self.levels.get((ix + dx, iz + dz), ())):
                        if abs(h2 - h) <= STEP:
                            near.add((ix + dx, iz + dz, k))
        return near

    def walkable(self, node):
        return node not in self.blocked and node not in self.extra

    def node_at(self, x, y, z, allow_blocked=False):
        best = None
        for r in range(0, 8):
            for ix in range(round(x / CELL) - r, round(x / CELL) + r + 1):
                for iz in range(round(z / CELL) - r, round(z / CELL) + r + 1):
                    for k, h in enumerate(self.levels.get((ix, iz), ())):
                        if not allow_blocked and (not self.walkable((ix, iz, k))):
                            continue
                        cost = math.hypot(ix * CELL - x, iz * CELL - z) + abs(h - y) * 2
                        if best is None or cost < best[0]:
                            best = (cost, (ix, iz, k))
            if best:
                return best[1]
        return None

    def height(self, node):
        return self.levels[node[0], node[1]][node[2]]

    def neighbours(self, node):
        ix, iz, k = node
        h = self.height(node)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            hs = self.levels.get((ix + dx, iz + dz))
            if not hs:
                continue
            for k2, h2 in enumerate(hs):
                m = (ix + dx, iz + dz, k2)
                if abs(h2 - h) <= STEP and self.walkable(m):
                    if dx and dz and (not (self._open(ix + dx, iz, h) and self._open(ix, iz + dz, h))):
                        continue
                    d = math.hypot(dx, dz)
                    yield (m, d * (1 + NEAR_COST) if m in self.near else d)

    def _open(self, ix, iz, h):
        return any((abs(h2 - h) <= STEP and self.walkable((ix, iz, k)) for k, h2 in enumerate(self.levels.get((ix, iz), ()))))

    def astar(self, start, goal):
        gx, gz = (goal[0], goal[1])
        heur = lambda n: math.hypot(n[0] - gx, n[1] - gz)
        openq, prev, cost = ([(heur(start), 0, start)], {start: None}, {start: 0})
        nearest, gh = (start, self.height(goal))
        near_cost = lambda n: heur(n) + abs(self.height(n) - gh) * 4
        while openq:
            _, g, n = heapq.heappop(openq)
            if near_cost(n) < near_cost(nearest):
                nearest = n
            if n == goal:
                break
            if g > cost[n]:
                continue
            for m, d in self.neighbours(n):
                g2 = g + d
                if g2 < cost.get(m, 1e+18):
                    cost[m], prev[m] = (g2, n)
                    heapq.heappush(openq, (g2 + heur(m), g2, m))
        n = goal if goal in prev else nearest
        path = []
        while n:
            path.append(n)
            n = prev[n]
        return path[::-1]

    def sight(self, a, b, h):
        (ax, az), (bx, bz) = (a, b)
        result = 'clear'
        for (px, pz), (qx, qz), lo, hi in self.walls:
            if lo > h + HEAD or hi <= h + 0.05:
                continue
            d = (bx - ax) * (qz - pz) - (bz - az) * (qx - px)
            if abs(d) < 1e-09:
                continue
            t = ((px - ax) * (qz - pz) - (pz - az) * (qx - px)) / d
            u = ((px - ax) * (bz - az) - (pz - az) * (bx - ax)) / d
            if 0 < t < 1 and 0 <= u <= 1:
                if hi > h + HEAD:
                    return 'wall'
                result = 'counter'
        return result

    def flood(self, start):
        cost, q = ({start: 0}, [(0, start)])
        while q:
            g, n = heapq.heappop(q)
            if g > cost[n]:
                continue
            for m, d in self.neighbours(n):
                if g + d < cost.get(m, 1e+18):
                    cost[m] = g + d
                    heapq.heappush(q, (g + d, m))
        return cost

    def _clear_line(self, a, b):
        (ax, az, _), (bx, bz, _) = (a, b)
        n = max(abs(bx - ax), abs(bz - az)) * 2
        if n == 0:
            return True
        h = self.height(a)
        start_near = a in self.near
        for i in range(1, n + 1):
            x, z = (ax + (bx - ax) * i / n, az + (bz - az) * i / n)
            ix, iz = (round(x), round(z))
            cand = [(k, h2) for k, h2 in enumerate(self.levels.get((ix, iz), ())) if abs(h2 - h) <= STEP]
            if not cand:
                return False
            k, h2 = min(cand, key=lambda c: abs(c[1] - h))
            node = (ix, iz, k)
            if not self.walkable(node) or (node in self.near and (not start_near)):
                return False
            h = h2
        return True

    def smooth(self, path):
        if len(path) < 3:
            return path
        out, i = ([path[0]], 0)
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1 and (not self._clear_line(path[i], path[j])):
                j -= 1
            out.append(path[j])
            i = j
        return out

    def waypoints(self, path):
        return [(n[0] * CELL, n[1] * CELL, self.height(n)) for n in self.smooth(path)[1:]]

def zone_grid(stub):
    zone = struct.unpack('<H', stub.read(ZONE, 2))[0]
    if zone not in GRIDS:
        tris = triangles(stub) or rom_triangles(f'F{zone - 20000:02d}')
        GRIDS[zone] = Grid(tris)
    return GRIDS[zone]


GRIDS = {}


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def narc(blob):
    assert blob[:4] == b'NARC', blob[:4]
    off = struct.unpack_from('<H', blob, 12)[0]
    sections = {}
    while off < len(blob):
        tag, size = (blob[off:off + 4], struct.unpack_from('<I', blob, off + 4)[0])
        sections[tag] = (off, size)
        off += size
    fat, _ = sections[b'BTAF']
    count = struct.unpack_from('<H', blob, fat + 8)[0]
    gmif = sections[b'GMIF'][0] + 8
    return [blob[gmif + s:gmif + e] for s, e in (struct.unpack_from('<II', blob, fat + 12 + 8 * i) for i in range(count))]


def narc_names(blob):
    files = narc(blob)
    off = struct.unpack_from('<H', blob, 12)[0]
    while blob[off:off + 4] != b'BTNF':
        off += struct.unpack_from('<I', blob, off + 4)[0]
    fnt = off + 8
    sub, first = struct.unpack_from('<IH', blob, fnt)
    out, p, i = ({}, fnt + sub, first)
    while blob[p]:
        n = blob[p] & 127
        out[blob[p + 1:p + 1 + n].decode('latin-1')] = files[i]
        p, i = (p + 1 + n, i + 1)
    return out


def lz77(blob):
    if not blob or blob[0] not in (16, 17):
        return blob
    kind, size = (blob[0], struct.unpack_from('<I', blob, 0)[0] >> 8)
    if size == 0:
        return blob
    out, i = (bytearray(), 4)
    while len(out) < size:
        flags = blob[i]
        i += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if not flags & 128 >> bit:
                out.append(blob[i])
                i += 1
                continue
            if kind == 16:
                n, disp = ((blob[i] >> 4) + 3, ((blob[i] & 15) << 8 | blob[i + 1]) + 1)
                i += 2
            else:
                ind = blob[i] >> 4
                if ind == 0:
                    n = ((blob[i] & 15) << 4 | blob[i + 1] >> 4) + 17
                    disp = ((blob[i + 1] & 15) << 8 | blob[i + 2]) + 1
                    i += 3
                elif ind == 1:
                    n = ((blob[i] & 15) << 12 | blob[i + 1] << 4 | blob[i + 2] >> 4) + 273
                    disp = ((blob[i + 2] & 15) << 8 | blob[i + 3]) + 1
                    i += 4
                else:
                    n, disp = (ind + 1, ((blob[i] & 15) << 8 | blob[i + 1]) + 1)
                    i += 2
            for _ in range(n):
                out.append(out[-disp])
    return bytes(out)

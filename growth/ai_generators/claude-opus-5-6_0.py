import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs(walls, src):
    d = {src: 0}
    q = deque([src])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS:
            c = (x + dx, y + dy)
            if 0 <= c[0] < N and 0 <= c[1] < N and c not in walls and c not in d:
                d[c] = d[(x, y)] + 1
                q.append(c)
    return d


def components(walls):
    seen, comps = set(), []
    for c in CELLS:
        if c not in walls and c not in seen:
            comp = sorted(bfs(walls, c))
            seen.update(comp)
            comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def connect(r, walls):
    """Carve short passages until all free cells are connected."""
    while True:
        comps = components(walls)
        if len(comps) < 2:
            return
        main, other = comps[0], comps[1]
        best = min(dist(a, b) for a in main for b in other)
        a, b = r.choice([(a, b) for a in main for b in other
                         if dist(a, b) == best])
        x, y = a
        while (x, y) != b:
            if x != b[0] and (y == b[1] or r.random() < 0.5):
                x += 1 if b[0] > x else -1
            else:
                y += 1 if b[1] > y else -1
            walls.discard((x, y))


def rect(x0, y0, w, h):
    return {(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)
            if 0 <= x < N and 0 <= y < N}


# ---------- layout families ----------

def open_space(r):
    return set(r.sample(CELLS, r.randint(0, 10)))


def scatter(r):
    p = r.uniform(0.12, 0.35)
    return {c for c in CELLS if r.random() < p}


def rooms(r):
    """Recursive subdivision into rooms with doorways."""
    walls = set()
    min_side = r.choice([2, 2, 3])

    def split(x0, y0, w, h, depth):
        can_x, can_y = w >= 2 * min_side + 1, h >= 2 * min_side + 1
        if not (can_x or can_y) or (depth >= 2 and r.random() < 0.25):
            return
        if can_x and (not can_y or w > h or (w == h and r.random() < 0.5)):
            k = r.randint(x0 + min_side, x0 + w - min_side - 1)
            line = [(k, y) for y in range(y0, y0 + h)]
            parts = [(x0, y0, k - x0, h), (k + 1, y0, x0 + w - k - 1, h)]
        else:
            k = r.randint(y0 + min_side, y0 + h - min_side - 1)
            line = [(x, k) for x in range(x0, x0 + w)]
            parts = [(x0, y0, w, k - y0), (x0, k + 1, w, y0 + h - k - 1)]
        walls.update(line)
        for door in r.sample(line, r.choice([1, 1, 2])):
            walls.discard(door)
        for part in parts:
            split(*part, depth + 1)

    split(0, 0, N, N, 0)
    connect(r, walls)
    return walls


def office(r):
    """A corridor with rooms on both sides."""
    width = r.choice([1, 1, 2])
    top = r.randint(3, 7 - width + 1)
    bottom = top + width + 1
    walls = set()
    for wall_y, ys in ((top, range(0, top)), (bottom, range(bottom + 1, N))):
        walls |= {(x, wall_y) for x in range(N)}
        x0 = 0
        while x0 < N:
            w = r.randint(2, 4)
            if N - (x0 + w + 1) < 2:
                w = N - x0
            walls |= {(x0 + w, y) for y in ys if x0 + w < N}
            walls.discard((r.randrange(x0, min(N, x0 + w)), wall_y))
            if x0 + w < N and r.random() < 0.25:
                walls.discard((x0 + w, r.choice(list(ys))))
            x0 += w + 1
    connect(r, walls)
    return walls


def maze(r):
    """Spanning-tree maze, with a random number of extra loops."""
    ox, oy = r.randint(0, 1), r.randint(0, 1)
    nodes = [(x, y) for x in range(ox, N, 2) for y in range(oy, N, 2)]
    walls = set(CELLS) - set(nodes)
    seen = {r.choice(nodes)}
    stack = list(seen)
    while stack:
        i = -1 if r.random() < 0.8 else r.randrange(len(stack))
        x, y = stack[i]
        opts = [(dx, dy) for dx, dy in DIRS
                if 0 <= x + 2 * dx < N and 0 <= y + 2 * dy < N
                and (x + 2 * dx, y + 2 * dy) not in seen]
        if not opts:
            stack.pop(i)
            continue
        dx, dy = r.choice(opts)
        walls.discard((x + dx, y + dy))
        nxt = (x + 2 * dx, y + 2 * dy)
        seen.add(nxt)
        stack.append(nxt)
    loops = r.choice([0, 0.1, 0.25, 0.45])
    return {c for c in walls
            if not ((c[0] - ox) % 2 != (c[1] - oy) % 2 and r.random() < loops)}


def streets(r):
    """City blocks separated by streets, with plazas, alleys and clutter."""
    def bands():
        out, p = [], r.randint(-2, 2)
        while p < N:
            size = r.randint(2, 4)
            out.append((p, size))
            p += size + r.choice([1, 1, 2, 2, 3])
        return out

    walls = set()
    columns, rows = bands(), bands()
    for x, w in columns:
        for y, h in rows:
            kind = r.random()
            if kind < 0.12:
                continue
            block = rect(x, y, w, h)
            if kind < 0.3:
                if r.random() < 0.5:
                    k = r.randrange(x, x + w)
                    block = {c for c in block if c[0] != k}
                else:
                    k = r.randrange(y, y + h)
                    block = {c for c in block if c[1] != k}
            elif kind < 0.42:
                block -= rect(x + r.choice([-1, 1]), y + r.choice([-1, 1]), w, h)
            walls |= block
    free = [c for c in CELLS if c not in walls]
    walls |= set(r.sample(free, min(len(free), r.randint(0, 4))))
    return walls


def cave(r):
    p = r.uniform(0.36, 0.46)
    walls = {c for c in CELLS if r.random() < p}
    for _ in range(r.randint(1, 3)):
        new = set()
        for x, y in CELLS:
            n = sum((x + i, y + j) in walls
                    for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)
            if n >= 5 or (n == 4 and (x, y) in walls):
                new.add((x, y))
        walls = new
    if r.random() < 0.6:
        connect(r, walls)
    return walls


def shelves(r):
    """Warehouse or shop aisles with cross passages."""
    walls = set()
    y = r.randint(0, 2)
    cross = set(r.sample(range(N), r.randint(1, 3)))
    aligned = r.random() < 0.5
    while y < N:
        thick = r.choice([1, 1, 2])
        gaps = cross if aligned else set(r.sample(range(N), r.randint(1, 4)))
        walls |= {c for c in rect(0, y, N, thick) if c[0] not in gaps}
        y += thick + r.choice([1, 1, 2])
    return walls


def barriers(r):
    """Long walls with few gaps, often forcing a winding route."""
    walls = set()
    x = r.randint(1, 3)
    side = r.randint(0, 1)
    winding = r.random() < 0.5
    while x < N - 1:
        if winding:
            gap = r.randint(0, 2) if side else N - 1 - r.randint(0, 2)
            side = 1 - side
        else:
            gap = r.randrange(N)
        gaps = {gap, gap + 1} if r.random() < 0.3 else {gap}
        walls |= {(x, y) for y in range(N) if y not in gaps}
        x += r.randint(2, 5)
    return walls


def pockets(r):
    """U- and L-shaped obstacles that create dead ends."""
    walls = set()
    for _ in range(r.randint(2, 6)):
        w, h = r.randint(3, 6), r.randint(3, 6)
        x, y = r.randint(-1, N - 3), r.randint(-1, N - 3)
        sides = [rect(x, y, w, 1), rect(x, y + h - 1, w, 1),
                 rect(x, y, 1, h), rect(x + w - 1, y, 1, h)]
        for s in r.sample(sides, r.choice([2, 3, 3])):
            walls |= s
    return walls


def pillars(r):
    """Halls with regularly spaced columns."""
    sx, sy = r.randint(2, 4), r.randint(2, 4)
    ox, oy = r.randrange(sx), r.randrange(sy)
    w = r.randint(1, sx - 1)
    h = r.randint(1, sy - 1)
    keep = r.uniform(0.7, 1.0)
    walls = set()
    for x in range(ox, N, sx):
        for y in range(oy, N, sy):
            if r.random() < keep:
                walls |= rect(x, y, min(w, 2), min(h, 2))
    return walls


def hybrid(r):
    """Two different environments joined together, e.g. street to building."""
    a, b = r.sample(BASE, 2)
    wa, wb = a(r), b(r)
    cut = r.randint(4, 8)
    walls = {c for c in wa if c[0] < cut} | {c for c in wb if c[0] >= cut}
    if r.random() < 0.5:
        walls |= {(cut, y) for y in range(N)}
        for y in r.sample(range(N), r.randint(1, 3)):
            walls.discard((cut, y))
    connect(r, walls)
    return walls


BASE = [open_space, scatter, rooms, office, maze, streets, cave,
        shelves, barriers, pockets, pillars]
FAMILIES = BASE + [hybrid]


# ---------- scenario assembly ----------

def vary(r, walls):
    """Random irregularities, footprint, rotation and reflection."""
    if r.random() < 0.3:
        for c in r.sample(CELLS, r.randint(1, 5)):
            walls ^= {c}
    if r.random() < 0.15:
        w, h = r.randint(2, 5), r.randint(2, 5)
        walls |= rect(r.choice([0, N - w]), r.choice([0, N - h]), w, h)
    fx, fy, swap = (r.random() < 0.5 for _ in range(3))
    out = set()
    for x, y in walls:
        x = N - 1 - x if fx else x
        y = N - 1 - y if fy else y
        out.add((y, x) if swap else (x, y))
    return out


def pick_endpoints(r, walls, comp):
    options = []
    for s in r.sample(comp, min(12, len(comp))):
        d = bfs(walls, s)
        goals = [g for g in comp if dist(s, g) >= 6]
        for g in r.sample(goals, min(12, len(goals))):
            options.append((s, g, d[g]))
    if not options:
        return None
    mode = r.random()
    if mode < 0.5:
        return r.choice(options)[:2]
    if mode < 0.75:
        options.sort(key=lambda o: o[2], reverse=True)
    else:
        options.sort(key=lambda o: o[2] - dist(o[0], o[1]), reverse=True)
    return r.choice(options[:max(1, len(options) // 10)])[:2]


def shortest_path(walls, start, goal):
    d = bfs(walls, goal)
    path, c = [start], start
    while c != goal:
        c = next((c[0] + dx, c[1] + dy) for dx, dy in DIRS
                 if d.get((c[0] + dx, c[1] + dy), -1) == d[c] - 1)
        path.append(c)
    return path


def place_agents(r, walls, comp, start, goal, count):
    free = [c for c in comp if dist(c, start) > 2 and c != goal]
    count = min(count, len(free))
    mode = r.choice(["uniform", "route", "crowd", "goal"])
    if mode == "uniform" or not count:
        return r.sample(free, count)
    if mode == "route":
        anchors = shortest_path(walls, start, goal)
    elif mode == "crowd":
        anchors = r.sample(free, min(len(free), r.randint(1, 2)))
    else:
        anchors = [goal]
    ranked = sorted(free, key=lambda c: min(dist(c, a) for a in anchors)
                    + r.uniform(0, 2.5))
    pool = ranked[:max(count, min(len(ranked), 2 * count + 2))]
    return r.sample(pool, count)


def make_scenario(r, family, n_agents):
    while True:
        walls = vary(r, family(r))
        comps = components(walls)
        if not comps or len(comps[0]) < 24:
            continue
        ends = pick_endpoints(r, walls, comps[0])
        if ends is None:
            continue
        start, goal = ends
        agents = place_agents(r, walls, comps[0], start, goal, n_agents)
        if len(agents) < n_agents:
            continue
        roll = r.random()
        if roll < 0.15:
            noise = 0.0
        elif roll < 0.25:
            noise = 0.05
        else:
            noise = round(r.uniform(0, 0.05), 4)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(c) for c in agents],
            "noise": noise,
        }


def deck(r, items):
    """Endless shuffled passes, so every item appears equally often."""
    while True:
        batch = list(items)
        r.shuffle(batch)
        for item in batch:
            yield item


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python3 gen.py SEED COUNT")
    r = random.Random(sys.argv[1])
    count = int(sys.argv[2])
    families = deck(r, FAMILIES)
    agent_counts = deck(r, range(9))
    seen, out = set(), []
    while len(out) < count:
        family, n_agents = next(families), next(agent_counts)
        while True:
            s = make_scenario(r, family, n_agents)
            key = json.dumps([s["walls"], s["start"], s["goal"]])
            if key not in seen:
                break
        seen.add(key)
        out.append(s)
    print(json.dumps(out))


if __name__ == "__main__":
    main()

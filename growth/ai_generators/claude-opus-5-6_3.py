import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]


def inside(x, y):
    return 0 <= x < N and 0 <= y < N


def neighbors(c):
    x, y = c
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if inside(x + dx, y + dy):
            yield (x + dx, y + dy)


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs(walls, src):
    """Return (distances, parents) for every cell reachable from src."""
    dist, parent = {src: 0}, {src: None}
    queue = deque([src])
    while queue:
        c = queue.popleft()
        for n in neighbors(c):
            if n not in walls and n not in dist:
                dist[n] = dist[c] + 1
                parent[n] = c
                queue.append(n)
    return dist, parent


# ---------- layout families: each returns a set of wall cells ----------

def open_space(r):
    return set(r.sample(CELLS, r.randint(0, 8)))


def scatter(r):
    density = r.uniform(0.08, 0.35)
    return {c for c in CELLS if r.random() < density}


def rooms(r):
    """Building interior: recursive subdivision with doorways."""
    walls = set()
    min_room = r.choice([2, 2, 3])
    stop = r.uniform(0.0, 0.3)

    def split(x0, y0, x1, y1, depth):
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if depth > 0 and r.random() < stop:
            return
        options = []
        for x in range(x0 + min_room, x1 - min_room + 1):
            # do not end a wall against an existing doorway
            if all(not inside(x, y) or (x, y) in walls for y in (y0 - 1, y1 + 1)):
                options.append(("v", x))
        for y in range(y0 + min_room, y1 - min_room + 1):
            if all(not inside(x, y) or (x, y) in walls for x in (x0 - 1, x1 + 1)):
                options.append(("h", y))
        if w > h + 1:
            options = [o for o in options if o[0] == "v"] or options
        elif h > w + 1:
            options = [o for o in options if o[0] == "h"] or options
        if not options:
            return
        axis, k = r.choice(options)
        if axis == "v":
            line = [(k, y) for y in range(y0, y1 + 1)]
        else:
            line = [(x, k) for x in range(x0, x1 + 1)]
        doors = set(r.sample(line, min(len(line), r.choice([1, 1, 2]))))
        walls.update(c for c in line if c not in doors)
        if axis == "v":
            split(x0, y0, k - 1, y1, depth + 1)
            split(k + 1, y0, x1, y1, depth + 1)
        else:
            split(x0, y0, x1, k - 1, depth + 1)
            split(x0, k + 1, x1, y1, depth + 1)

    split(0, 0, N - 1, N - 1, 0)
    return walls


def corridor(r):
    """Hallway with rooms on both sides, each with a door."""
    walls = set()
    width = r.randint(1, 3)
    top = r.randint(3, N - width - 4)
    for row, ys in ((top - 1, range(0, top - 1)),
                    (top + width, range(top + width + 1, N))):
        walls.update((x, row) for x in range(N))
        start = 0
        while start < N:
            end = min(N, start + r.randint(2, 4))
            if N - end < 3:
                end = N
            walls.discard((r.randrange(start, end), row))
            if end < N:
                divider = {(end, y) for y in ys}
                if r.random() < 0.25:
                    divider.discard((end, r.choice(list(ys))))
                walls |= divider
            start = end + 1
    return walls


def streets(r):
    """City blocks separated by streets, with occasional alleys and plazas."""
    def bands():
        blocked, p = [], r.randint(0, 2)
        while p < N:
            size = r.randint(2, 4)
            blocked.append([q for q in range(p, p + size) if q < N])
            p += size + r.randint(1, 2)
        return blocked

    walls = set()
    columns, rows = bands(), bands()
    for xs in columns:
        for ys in rows:
            roll = r.random()
            if roll < 0.12:
                continue  # plaza
            block = {(x, y) for x in xs for y in ys}
            if roll < 0.3:
                alley = r.choice(xs)
                block = {c for c in block if c[0] != alley}
            elif roll < 0.45:
                block.discard((r.choice(xs), r.choice(ys)))
            walls |= block
    return walls


def maze(r):
    """Spanning-tree maze with some loops opened up."""
    ox, oy = r.randint(0, 1), r.randint(0, 1)
    nodes = [(x, y) for x in range(ox, N, 2) for y in range(oy, N, 2)]
    node_set = set(nodes)
    first = r.choice(nodes)
    opened, stack = {first}, [first]
    while stack:
        x, y = stack[-1]
        nxt = [(x + dx, y + dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
               if (x + dx, y + dy) in node_set and (x + dx, y + dy) not in opened]
        if not nxt:
            stack.pop()
            continue
        n = r.choice(nxt)
        opened.add(((x + n[0]) // 2, (y + n[1]) // 2))
        opened.add(n)
        stack.append(n)
    walls = set(CELLS) - opened
    loops = r.uniform(0.0, 0.3)
    return {c for c in sorted(walls) if r.random() >= loops}


def cave(r):
    """Irregular organic obstacles from cellular automata."""
    density = r.uniform(0.35, 0.47)
    walls = {c for c in CELLS if r.random() < density}
    for _ in range(r.randint(1, 3)):
        new = set()
        for x, y in CELLS:
            count = sum((x + dx, y + dy) in walls
                        for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if count >= 5:
                new.add((x, y))
        walls = new
    return walls


def pillars(r):
    """Regular columns or shelves, as in halls, shops and warehouses."""
    w, h = r.choice([(1, 1), (1, 2), (2, 2), (1, 4), (1, 3)])
    gx, gy = r.randint(1, 2), r.randint(1, 2)
    ox, oy = r.randint(0, 2), r.randint(0, 2)
    missing = r.uniform(0.0, 0.25)
    walls = set()
    for x in range(ox, N, w + gx):
        for y in range(oy, N, h + gy):
            if r.random() >= missing:
                walls.update((x + i, y + j) for i in range(w) for j in range(h)
                             if inside(x + i, y + j))
    return walls


def barriers(r):
    """Long walls with narrow gaps, forcing detours and bottlenecks."""
    walls = set()
    x = r.randint(1, 3)
    while x < N - 1:
        gaps = set(r.sample(range(N), r.choice([1, 1, 2, 3])))
        if r.random() < 0.4:
            gaps = {r.choice([0, N - 1])}
        walls.update((x, y) for y in range(N) if y not in gaps)
        x += r.randint(2, 5)
    return walls


def dead_ends(r):
    """U-shaped pockets that trap greedy navigation."""
    walls = set()
    for _ in range(r.randint(2, 5)):
        w, h = r.randint(3, 6), r.randint(3, 6)
        x0, y0 = r.randint(0, N - w), r.randint(0, N - h)
        sides = {
            "l": [(x0, y) for y in range(y0, y0 + h)],
            "r": [(x0 + w - 1, y) for y in range(y0, y0 + h)],
            "b": [(x, y0) for x in range(x0, x0 + w)],
            "t": [(x, y0 + h - 1) for x in range(x0, x0 + w)],
        }
        skip = r.choice("lrbt")
        for name, cells in sides.items():
            if name != skip:
                walls.update(cells)
        walls.difference_update(sides[skip][1:-1])
    return walls


LAYOUTS = [open_space, scatter, rooms, corridor, streets,
           maze, cave, pillars, barriers, dead_ends]


# ---------- scenario assembly ----------

def vary(r, walls):
    """Random rotation/reflection plus occasional clutter and openings."""
    flip_x, flip_y, swap = (r.random() < 0.5 for _ in range(3))
    out = set()
    for x, y in walls:
        if flip_x:
            x = N - 1 - x
        if flip_y:
            y = N - 1 - y
        out.add((y, x) if swap else (x, y))
    if r.random() < 0.35:
        for c in r.sample(CELLS, r.randint(1, 6)):
            if c in out:
                out.remove(c)
            else:
                out.add(c)
    return out


def pick_goal(r, start, dist):
    far = sorted(c for c in dist if manhattan(start, c) >= 6)
    if not far:
        return None
    mode = r.random()
    if mode < 0.5:
        return r.choice(far)
    r.shuffle(far)
    if mode < 0.75:  # long routes
        far.sort(key=lambda c: -dist[c])
    else:            # routes with large detours
        far.sort(key=lambda c: manhattan(start, c) - dist[c])
    return r.choice(far[:max(1, len(far) // 6)])


def place_agents(r, walls, start, goal, dist, parent):
    spots = sorted(c for c in dist if c != goal and manhattan(c, start) > 2)
    count = min(r.randint(0, 8), len(spots))
    if count == 0:
        return []
    r.shuffle(spots)
    mode = r.choice(["random", "route", "crowd", "bottleneck", "goal"])
    if mode == "route":
        path, c = [], goal
        while c is not None:
            path.append(c)
            c = parent[c]
        spots.sort(key=lambda s: min(manhattan(s, p) for p in path)
                   + r.uniform(0, 3))
    elif mode == "crowd":
        center = spots[0]
        spots.sort(key=lambda s: manhattan(s, center) + r.uniform(0, 2))
    elif mode == "bottleneck":
        spots.sort(key=lambda s: sum(n not in walls for n in neighbors(s))
                   + r.uniform(0, 1.5))
    elif mode == "goal":
        spots.sort(key=lambda s: manhattan(s, goal) + r.uniform(0, 4))
    return spots[:count]


def pick_noise(r):
    roll = r.random()
    if roll < 0.15:
        return 0.0
    if roll < 0.25:
        return 0.05
    return round(r.uniform(0.0, 0.05), 4)


def make_scenario(r, layout):
    while True:
        walls = vary(r, layout(r))
        free = [c for c in CELLS if c not in walls]
        if len(free) < 25:
            continue
        start = r.choice(free)
        dist, parent = bfs(walls, start)
        if len(dist) < 20:
            continue
        goal = pick_goal(r, start, dist)
        if goal is None:
            continue
        agents = place_agents(r, walls, start, goal, dist, parent)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(c) for c in agents],
            "noise": pick_noise(r),
        }


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python3 gen.py SEED COUNT")
    r = random.Random(sys.argv[1])
    count = int(sys.argv[2])
    scenarios, seen, deck = [], set(), []
    while len(scenarios) < count:
        if not deck:  # cycle through all families for balanced coverage
            deck = LAYOUTS[:]
            r.shuffle(deck)
        s = make_scenario(r, deck.pop())
        key = json.dumps([s["walls"], s["start"], s["goal"]])
        if key in seen:
            continue
        seen.add(key)
        scenarios.append(s)
    print(json.dumps(scenarios))


if __name__ == "__main__":
    main()

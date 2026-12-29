import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbours(c):
    for dx, dy in DIRS:
        x, y = c[0] + dx, c[1] + dy
        if 0 <= x < N and 0 <= y < N:
            yield (x, y)


# ---------- layout families: each returns a set of wall cells ----------

def open_space(r):
    return set(r.sample(CELLS, r.randint(0, 8)))


def scatter(r):
    p = r.uniform(0.1, 0.35)
    return {c for c in CELLS if r.random() < p}


def rooms(r):
    # Recursive division: walls on odd lines, doors on even cells,
    # so a later wall can never block an earlier door.
    walls = set()
    min_size = r.choice([3, 4, 5])

    def split(x0, y0, x1, y1):
        w, h = x1 - x0 + 1, y1 - y0 + 1
        vertical = w > h or (w == h and r.random() < 0.5)
        lo, hi = (x0, x1) if vertical else (y0, y1)
        a, b = (y0, y1) if vertical else (x0, x1)
        options = [k for k in range(lo + 1, hi) if k % 2 == 1]
        if hi - lo + 1 <= min_size or not options:
            return
        k = r.choice(options)
        evens = [i for i in range(a, b + 1) if i % 2 == 0]
        doors = set(r.sample(evens, min(len(evens), r.choice([1, 1, 2]))))
        for i in range(a, b + 1):
            if i not in doors:
                walls.add((k, i) if vertical else (i, k))
        if vertical:
            split(x0, y0, k - 1, y1)
            split(k + 1, y0, x1, y1)
        else:
            split(x0, y0, x1, k - 1)
            split(x0, k + 1, x1, y1)

    split(0, 0, N - 1, N - 1)
    return walls


def maze(r):
    free = {(0, 0)}
    stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        options = [(x + 2 * dx, y + 2 * dy, x + dx, y + dy)
                   for dx, dy in DIRS
                   if 0 <= x + 2 * dx < N and 0 <= y + 2 * dy < N
                   and (x + 2 * dx, y + 2 * dy) not in free]
        if not options:
            stack.pop()
            continue
        nx, ny, mx, my = r.choice(options)
        free.add((mx, my))
        free.add((nx, ny))
        stack.append((nx, ny))
    walls = [c for c in CELLS if c not in free]
    loops = r.uniform(0.0, 0.3)
    return {c for c in walls if r.random() >= loops}


def streets(r):
    def lanes():
        out = set()
        p = r.randint(0, 3)
        while p < N:
            width = r.choice([1, 1, 2])
            out.update(range(p, min(N, p + width)))
            p += width + r.randint(2, 4)
        return out

    xs, ys = lanes(), lanes()
    walls = {(x, y) for x, y in CELLS if x not in xs and y not in ys}
    # Turn some building corners or whole patches into open squares.
    for _ in range(r.randint(0, 3)):
        cx, cy = r.choice(CELLS)
        size = r.randint(1, 3)
        walls -= {(x, y) for x in range(cx, cx + size)
                  for y in range(cy, cy + size)}
    # Roadworks or parked vehicles.
    for _ in range(r.randint(0, 3)):
        walls.add((r.choice(sorted(xs)), r.choice(sorted(ys))))
    return walls


def office(r):
    # A central corridor with rooms on both sides.
    top = r.randint(3, 6)
    bottom = top + r.randint(1, 2)
    walls = set()
    for side_wall, far in ((top - 1, range(0, top - 1)),
                           (bottom + 1, range(bottom + 2, N))):
        x = 0
        while x < N:
            end = min(N, x + r.randint(2, 4))
            if N - end < 2:
                end = N
            door = r.randrange(x, end)
            walls.update((i, side_wall) for i in range(x, end) if i != door)
            if end < N:
                walls.update((end, y) for y in far)
                walls.add((end, side_wall))
            x = end + 1
    return walls


def cave(r):
    p = r.uniform(0.36, 0.46)
    walls = {c for c in CELLS if r.random() < p}
    for _ in range(r.randint(1, 3)):
        new = set()
        for x, y in CELLS:
            n = sum((x + dx, y + dy) in walls
                    for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if n >= 5:
                new.add((x, y))
        walls = new
    return walls


def shelves(r):
    # Warehouse or shop aisles with cross-gaps.
    walls = set()
    y = r.randint(1, 2)
    while y < N - 1:
        lo, hi = r.randint(0, 2), r.randint(N - 3, N - 1)
        gaps = set(r.sample(range(N), r.randint(1, 3)))
        walls.update((x, y) for x in range(lo, hi + 1) if x not in gaps)
        y += r.randint(2, 3)
    return walls


def pillars(r):
    sx, sy = r.randint(2, 4), r.randint(2, 4)
    ox, oy = r.randint(0, 2), r.randint(0, 2)
    size = 2 if min(sx, sy) >= 3 and r.random() < 0.5 else 1
    return {(x, y) for x, y in CELLS
            if x >= ox and y >= oy
            and (x - ox) % sx < size and (y - oy) % sy < size}


def barriers(r):
    # Long walls with one narrow gap each: bottlenecks and detours.
    walls = set()
    x = r.randint(1, 4)
    while x < N - 1:
        gap = r.choice([0, N - 1, r.randrange(N)])
        width = r.choice([1, 1, 2])
        walls.update((x, y) for y in range(N)
                     if not gap <= y < gap + width)
        x += r.randint(2, 5)
    return walls


def blocks(r):
    # Overlapping rectangular obstacles, some hollow with an opening.
    walls = set()
    for _ in range(r.randint(3, 7)):
        w, h = r.randint(1, 5), r.randint(1, 5)
        x0, y0 = r.randint(0, N - w), r.randint(0, N - h)
        rect = [(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)]
        if w >= 3 and h >= 3 and r.random() < 0.6:
            rect = [(x, y) for x, y in rect
                    if x in (x0, x0 + w - 1) or y in (y0, y0 + h - 1)]
            rect.remove(r.choice(rect))
        walls.update(rect)
    return walls


FAMILIES = [open_space, scatter, rooms, maze, streets, office,
            cave, shelves, pillars, barriers, blocks]


# ---------- scenario assembly ----------

def vary(r, walls):
    """Random rotation/reflection plus occasional small irregularities."""
    swap, fx, fy = (r.random() < 0.5 for _ in range(3))
    out = set()
    for x, y in walls:
        if swap:
            x, y = y, x
        out.add((N - 1 - x if fx else x, N - 1 - y if fy else y))
    if r.random() < 0.4:
        for c in r.sample(CELLS, r.randint(1, 6)):
            if c in out:
                out.remove(c)
            else:
                out.add(c)
    return out


def bfs(start, walls):
    """Return shortest path lengths and predecessors from start."""
    d, prev = {start: 0}, {start: None}
    queue = deque([start])
    while queue:
        c = queue.popleft()
        for n in neighbours(c):
            if n not in walls and n not in d:
                d[n] = d[c] + 1
                prev[n] = c
                queue.append(n)
    return d, prev


def place_agents(r, start, goal, d, prev):
    allowed = [c for c in sorted(d) if dist(c, start) > 2 and c != goal]
    count = min(r.randint(0, 8), len(allowed))
    if count == 0:
        return []
    style = r.choice(["uniform", "crowd", "route", "mixed"])
    path = set()
    c = goal
    while c is not None:
        path.add(c)
        c = prev[c]
    centre = r.choice(allowed)

    def weight(cell):
        crowd = 1.0 / (1 + dist(cell, centre)) ** 2
        route = 1.0 if cell in path else (
            0.4 if any(n in path for n in neighbours(cell)) else 0.05)
        return {"uniform": 1.0, "crowd": crowd, "route": route,
                "mixed": 0.1 + crowd + route}[style]

    agents = []
    for _ in range(count):
        pick = r.choices(allowed, [weight(a) for a in allowed])[0]
        allowed.remove(pick)
        agents.append(pick)
    return agents


def make_scenario(r, family):
    while True:
        walls = vary(r, family(r))
        free = [c for c in CELLS if c not in walls]
        if len(free) < 30:
            continue
        start = r.choice(free)
        d, prev = bfs(start, walls)
        if len(d) < 25:
            continue
        goals = [c for c in sorted(d) if dist(c, start) >= 6]
        if not goals:
            continue
        mode = r.random()
        if mode < 0.3:    # favour goals that need a detour
            weights = [1 + (d[g] - dist(g, start)) ** 2 for g in goals]
            goal = r.choices(goals, weights)[0]
        elif mode < 0.5:  # favour long routes
            goal = r.choices(goals, [d[g] ** 2 for g in goals])[0]
        else:
            goal = r.choice(goals)
        agents = place_agents(r, start, goal, d, prev)
        noise = 0.0 if r.random() < 0.15 else round(r.uniform(0, 0.05), 4)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(a) for a in agents],
            "noise": noise,
        }


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python3 gen.py SEED COUNT")
    try:
        count = int(sys.argv[2])
    except ValueError:
        sys.exit("COUNT must be an integer")
    if count < 0:
        sys.exit("COUNT must not be negative")
    try:
        r = random.Random(int(sys.argv[1]))
    except ValueError:
        r = random.Random(sys.argv[1])

    scenarios, seen, deck = [], set(), []
    while len(scenarios) < count:
        if not deck:  # deal families evenly, in shuffled order
            deck = FAMILIES[:]
            r.shuffle(deck)
        family = deck.pop()
        while True:
            s = make_scenario(r, family)
            key = json.dumps([s["walls"], s["start"], s["goal"]])
            if key not in seen:
                break
        seen.add(key)
        scenarios.append(s)
    print(json.dumps(scenarios))


if __name__ == "__main__":
    main()

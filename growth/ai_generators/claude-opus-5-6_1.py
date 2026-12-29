import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs(walls, src):
    """Return (distance, parent) maps for every cell reachable from src."""
    dist, parent = {src: 0}, {src: None}
    queue = deque([src])
    while queue:
        c = queue.popleft()
        for dx, dy in DIRS:
            n = (c[0] + dx, c[1] + dy)
            if (0 <= n[0] < N and 0 <= n[1] < N
                    and n not in walls and n not in dist):
                dist[n] = dist[c] + 1
                parent[n] = c
                queue.append(n)
    return dist, parent


def largest_component(walls):
    seen, best = set(), []
    for c in CELLS:
        if c not in walls and c not in seen:
            comp = bfs(walls, c)[0]
            seen.update(comp)
            if len(comp) > len(best):
                best = sorted(comp)
    return best


# ---------- layout families ----------

def open_space(r):
    """Plaza or hall with few or no obstacles."""
    return set(r.sample(CELLS, r.randint(0, 8)))


def scatter(r):
    """Random clutter at varied density."""
    p = r.uniform(0.08, 0.35)
    return {c for c in CELLS if r.random() < p}


def furniture(r):
    """Rectangular obstacles of varied size."""
    walls = set()
    for _ in range(r.randint(3, 9)):
        w, h = r.randint(1, 4), r.randint(1, 4)
        x0, y0 = r.randint(0, N - w), r.randint(0, N - h)
        walls |= {(x, y) for x in range(x0, x0 + w)
                  for y in range(y0, y0 + h)}
    return walls


def rooms(r):
    """Recursively divided building with doorways."""
    walls = set()
    min_size = r.choice([2, 2, 3])
    extra_door = r.uniform(0, 0.5)

    def split(x0, y0, x1, y1, depth):
        w, h = x1 - x0 + 1, y1 - y0 + 1
        can_v, can_h = w >= 2 * min_size + 1, h >= 2 * min_size + 1
        if not (can_v or can_h) or (depth >= 2 and r.random() < 0.2):
            return
        vertical = can_v and (not can_h or r.random() < w / (w + h))
        if vertical:
            x = r.randint(x0 + min_size, x1 - min_size)
            line = [(x, y) for y in range(y0, y1 + 1)]
        else:
            y = r.randint(y0 + min_size, y1 - min_size)
            line = [(x, y) for x in range(x0, x1 + 1)]
        doors = 2 if r.random() < extra_door else 1
        gaps = r.sample(line, min(doors, len(line)))
        walls.update(c for c in line if c not in gaps)
        if vertical:
            split(x0, y0, x - 1, y1, depth + 1)
            split(x + 1, y0, x1, y1, depth + 1)
        else:
            split(x0, y0, x1, y - 1, depth + 1)
            split(x0, y + 1, x1, y1, depth + 1)
        # Keep both sides of each doorway clear of later walls.
        for gx, gy in gaps:
            walls.discard((gx, gy))
            for d in ((1, 0), (-1, 0)) if vertical else ((0, 1), (0, -1)):
                walls.discard((gx + d[0], gy + d[1]))

    split(0, 0, N - 1, N - 1, 0)
    return walls


def office(r):
    """Central corridor with rooms opening onto it from both sides."""
    width = r.randint(1, 3)
    top = r.randint(3, N - width - 3)
    bottom = top + width - 1
    walls = set()
    for wall_y, ys in ((top - 1, range(0, top - 1)),
                       (bottom + 1, range(bottom + 2, N))):
        walls |= {(x, wall_y) for x in range(N)}
        left = 0
        while left < N:
            right = min(N - 1, left + r.randint(2, 4) - 1)
            if N - 1 - right < 3:
                right = N - 1
            walls.discard((r.randint(left, right), wall_y))
            if right < N - 1:
                side = [(right + 1, y) for y in ys]
                walls.update(side)
                if side and r.random() < 0.25:
                    walls.discard(r.choice(side))
            left = right + 2
    return walls


def maze(r):
    """Spanning-tree maze, with a random share of loops added."""
    walls = {c for c in CELLS if c[0] % 2 or c[1] % 2}
    cur = (2 * r.randrange(6), 2 * r.randrange(6))
    seen, stack = {cur}, [cur]
    while stack:
        x, y = stack[-1]
        options = [(x + 2 * dx, y + 2 * dy) for dx, dy in DIRS
                   if 0 <= x + 2 * dx < N and 0 <= y + 2 * dy < N
                   and (x + 2 * dx, y + 2 * dy) not in seen]
        if not options:
            stack.pop()
            continue
        nxt = r.choice(options)
        walls.discard(((x + nxt[0]) // 2, (y + nxt[1]) // 2))
        seen.add(nxt)
        stack.append(nxt)
    loops = r.choice([0.0, 0.1, 0.25, 0.45])
    return {c for c in sorted(walls)
            if (c[0] % 2 and c[1] % 2) or r.random() >= loops}


def streets(r):
    """City blocks separated by streets, with occasional alleys and lots."""
    def bands():
        out, p = [], r.randint(0, 2)
        while p < N:
            size = r.randint(2, 4)
            out.append(range(p, min(N, p + size)))
            p += size + r.choice([1, 1, 2, 2, 3])
        return out

    walls = set()
    columns, rows = bands(), bands()
    for bx in columns:
        for by in rows:
            if r.random() < 0.12:
                continue  # open lot or park
            block = {(x, y) for x in bx for y in by}
            if len(bx) >= 3 and r.random() < 0.25:
                alley = r.choice(list(bx)[1:-1])
                block = {c for c in block if c[0] != alley}
            walls |= block
    if r.random() < 0.3:  # roadworks or parked vehicles
        walls |= set(r.sample(CELLS, r.randint(1, 5)))
    return walls


def shelves(r):
    """Warehouse or shop aisles with cross-gaps."""
    walls = set()
    x = r.randint(0, 2)
    while x < N:
        thick = r.choice([1, 1, 2])
        lo, hi = r.randint(0, 2), N - 1 - r.randint(0, 2)
        gaps = set(r.sample(range(N), r.randint(1, 3)))
        walls |= {(i, y) for i in range(x, min(N, x + thick))
                  for y in range(lo, hi + 1) if y not in gaps}
        x += thick + r.choice([1, 1, 2, 3])
    return walls


def pillars(r):
    """Regular columns, as in a car park or lobby."""
    sx, sy = r.randint(2, 4), r.randint(2, 4)
    ox, oy = r.randrange(sx), r.randrange(sy)
    keep = r.uniform(0.7, 1.0)
    return {(x, y) for x, y in CELLS
            if x % sx == ox and y % sy == oy and r.random() < keep}


def cave(r):
    """Irregular organic shapes from cellular automata."""
    p = r.uniform(0.36, 0.48)
    walls = {c for c in CELLS if r.random() < p}
    for _ in range(r.randint(1, 3)):
        walls = {(x, y) for x, y in CELLS
                 if sum((x + i, y + j) in walls
                        for i in (-1, 0, 1) for j in (-1, 0, 1)) >= 5}
    return walls


def serpentine(r):
    """Long barriers with gaps at alternating ends, forcing detours."""
    walls = set()
    x, low = r.randint(1, 3), r.random() < 0.5
    while x < N - 1:
        gap = r.randint(1, 3)
        ys = range(gap, N) if low else range(0, N - gap)
        walls |= {(x, y) for y in ys}
        low = not low
        x += r.randint(2, 4)
    return walls


def bottleneck(r):
    """Two areas joined by one or two narrow openings."""
    x, thick = r.randint(3, 7), r.randint(1, 3)
    gaps = set(r.sample(range(N), r.choice([1, 1, 2])))
    walls = {(i, y) for i in range(x, x + thick)
             for y in range(N) if y not in gaps}
    p = r.uniform(0, 0.15)
    walls |= {c for c in CELLS
              if not x - 1 <= c[0] <= x + thick and r.random() < p}
    return walls


def dead_ends(r):
    """U-shaped pockets that trap greedy navigation."""
    walls = set()
    for _ in range(r.randint(2, 4)):
        w, h = r.randint(3, 6), r.randint(3, 6)
        x0, y0 = r.randint(0, N - w), r.randint(0, N - h)
        x1, y1 = x0 + w - 1, y0 + h - 1
        sides = [[(x0, y) for y in range(y0, y1 + 1)],
                 [(x1, y) for y in range(y0, y1 + 1)],
                 [(x, y0) for x in range(x0, x1 + 1)],
                 [(x, y1) for x in range(x0, x1 + 1)]]
        opening = r.randrange(4)
        inside = {(x, y) for x in range(x0 + 1, x1)
                  for y in range(y0 + 1, y1)}
        walls -= inside
        for i, side in enumerate(sides):
            if i != opening:
                walls.update(side)
        walls.difference_update(sides[opening][1:-1])
    return walls


BASIC = [open_space, scatter, furniture, rooms, office, maze, streets,
         shelves, pillars, cave, serpentine, bottleneck, dead_ends]


def hybrid(r):
    """Two different families side by side, e.g. a building on a street."""
    a, b = r.sample(BASIC, 2)
    wa, wb = transform(r, a(r)), transform(r, b(r))
    cut = r.randint(4, 8)
    return {c for c in wa if c[0] < cut} | {c for c in wb if c[0] >= cut}


FAMILIES = BASIC + [hybrid, hybrid]


def transform(r, walls):
    """Random rotation/reflection, so no direction is favoured."""
    fx, fy, swap = (r.random() < 0.5 for _ in range(3))
    out = set()
    for x, y in walls:
        if fx:
            x = N - 1 - x
        if fy:
            y = N - 1 - y
        out.add((y, x) if swap else (x, y))
    return out


def perturb(r, walls):
    """Sometimes add or remove a few cells to break up regularity."""
    if r.random() < 0.35:
        for c in r.sample(CELLS, r.randint(1, 5)):
            walls ^= {c}
    return walls


# ---------- start, goal, agents, noise ----------

def pick_endpoints(r, walls, comp):
    mode = r.choice(["any", "any", "far", "detour", "near"])
    for _ in range(20):
        start = r.choice(comp)
        dist, parent = bfs(walls, start)
        goals = sorted(c for c in dist if manhattan(start, c) >= 6)
        if not goals:
            continue
        if mode == "far":
            goals.sort(key=lambda c: -dist[c])
        elif mode == "detour":
            goals.sort(key=lambda c: manhattan(start, c) - dist[c])
        elif mode == "near":
            goals.sort(key=lambda c: dist[c])
        if mode != "any":
            goals = goals[:max(1, len(goals) // 5)]
        goal = r.choice(goals)
        path, c = [], goal
        while c is not None:
            path.append(c)
            c = parent[c]
        return start, goal, path
    return None


def pick_agents(r, walls, comp, start, goal, path, count):
    free = [c for c in comp if c != goal and manhattan(c, start) > 2]
    count = min(count, len(free))
    mode = r.choice(["uniform", "path", "crowd", "goal", "narrow", "mixed"])
    centre = r.choice(free) if free else goal

    def weight(c, m):
        if m == "path":
            return 1.0 / (1 + min(manhattan(c, p) for p in path)) ** 2
        if m == "crowd":
            return 1.0 / (1 + manhattan(c, centre)) ** 2
        if m == "goal":
            return 1.0 / (1 + manhattan(c, goal)) ** 2
        if m == "narrow":
            exits = sum(0 <= c[0] + dx < N and 0 <= c[1] + dy < N
                        and (c[0] + dx, c[1] + dy) not in walls
                        for dx, dy in DIRS)
            return 6.0 if exits <= 2 else 1.0
        return 1.0

    agents = []
    for _ in range(count):
        m = mode
        if mode == "mixed":
            m = r.choice(["uniform", "path", "crowd", "goal", "narrow"])
        c = r.choices(free, weights=[weight(f, m) for f in free])[0]
        free.remove(c)
        agents.append(c)
    return agents


def pick_noise(r):
    u = r.random()
    if u < 0.15:
        return 0.0
    if u < 0.25:
        return 0.05
    return round(r.uniform(0.0, 0.05), 4)


def make_scenario(r, family, agent_count):
    while True:
        walls = perturb(r, transform(r, family(r)))
        comp = largest_component(walls)
        if len(comp) < 24:
            continue
        ends = pick_endpoints(r, walls, comp)
        if ends is None:
            continue
        start, goal, path = ends
        agents = pick_agents(r, walls, comp, start, goal, path, agent_count)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(c) for c in agents],
            "noise": pick_noise(r),
        }


def shuffled_cycle(r, items):
    """Yield items in shuffled rounds, giving balanced coverage."""
    while True:
        batch = list(items)
        r.shuffle(batch)
        for item in batch:
            yield item


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python3 gen.py SEED COUNT")
    try:
        seed = int(sys.argv[1])
    except ValueError:
        seed = sys.argv[1]
    try:
        count = int(sys.argv[2])
    except ValueError:
        sys.exit("COUNT must be an integer")
    if count < 0:
        sys.exit("COUNT must be non-negative")

    r = random.Random(seed)
    families = shuffled_cycle(r, FAMILIES)
    agent_counts = shuffled_cycle(r, range(9))
    scenarios, seen = [], set()
    while len(scenarios) < count:
        family, agent_count = next(families), next(agent_counts)
        while True:
            s = make_scenario(r, family, agent_count)
            key = json.dumps([s["walls"], s["start"], s["goal"],
                              sorted(s["agents"])])
            if key not in seen:
                break
        seen.add(key)
        scenarios.append(s)
    print(json.dumps(scenarios))


if __name__ == "__main__":
    main()

import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]


def neighbors(c):
    x, y = c
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if 0 <= x + dx < N and 0 <= y + dy < N:
            yield (x + dx, y + dy)


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs(walls, start):
    dist, parent, queue = {start: 0}, {start: None}, deque([start])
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
    density = r.uniform(0.08, 0.36)
    return {c for c in CELLS if r.random() < density}


def furniture(r):
    walls = set()
    for _ in range(r.randint(3, 9)):
        w, h = r.randint(1, 4), r.randint(1, 4)
        x, y = r.randint(0, N - w), r.randint(0, N - h)
        hollow = r.random() < 0.3  # L-shaped piece
        for i in range(w):
            for j in range(h):
                if not hollow or i == 0 or j == 0:
                    walls.add((x + i, y + j))
    return walls


def rooms(r):
    walls = set()
    min_size = r.choice([2, 2, 3])
    stop = r.uniform(0.0, 0.3)

    def split(x0, y0, x1, y1, depth):
        w, h = x1 - x0 + 1, y1 - y0 + 1
        can_v, can_h = w >= 2 * min_size + 1, h >= 2 * min_size + 1
        if not (can_v or can_h) or (depth > 0 and r.random() < stop):
            return
        if can_v and can_h:
            vertical = r.random() < w / (w + h)
        else:
            vertical = can_v
        doors = r.choice([1, 1, 2, 3])
        if vertical:
            k = r.randint(x0 + min_size, x1 - min_size)
            line = [(k, y) for y in range(y0, y1 + 1)]
        else:
            k = r.randint(y0 + min_size, y1 - min_size)
            line = [(x, k) for x in range(x0, x1 + 1)]
        walls.update(set(line) - set(r.sample(line, min(doors, len(line)))))
        if vertical:
            split(x0, y0, k - 1, y1, depth + 1)
            split(k + 1, y0, x1, y1, depth + 1)
        else:
            split(x0, y0, x1, k - 1, depth + 1)
            split(x0, k + 1, x1, y1, depth + 1)

    split(0, 0, N - 1, N - 1, 0)
    return walls


def maze(r):
    walls = set(CELLS)
    first = (2 * r.randrange(6), 2 * r.randrange(6))
    walls.discard(first)
    stack = [first]
    while stack:
        x, y = stack[-1]
        options = [(x + dx, y + dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                   if 0 <= x + dx < N and 0 <= y + dy < N
                   and (x + dx, y + dy) in walls]
        if not options:
            stack.pop()
            continue
        n = r.choice(options)
        walls.discard(((x + n[0]) // 2, (y + n[1]) // 2))
        walls.discard(n)
        stack.append(n)
    # Remove some walls so that many mazes contain loops.
    opening = r.choice([0.0, 0.08, 0.2, 0.35])
    return {c for c in walls if r.random() >= opening}


def street_lines(r):
    lines, pos = set(), r.randint(0, 2)
    while pos < N:
        width = r.choice([1, 1, 2])
        lines.update(range(pos, min(N, pos + width)))
        pos += width + r.randint(2, 4)
    return lines


def streets(r):
    xs, ys = street_lines(r), street_lines(r)
    walls = {(x, y) for x, y in CELLS if x not in xs and y not in ys}
    if r.random() < 0.5:  # plazas or alleys cut into the blocks
        for _ in range(r.randint(1, 3)):
            x, y = r.randrange(N), r.randrange(N)
            w, h = r.randint(1, 4), r.randint(1, 4)
            walls -= {(x + i, y + j) for i in range(w) for j in range(h)}
    roads = [c for c in CELLS if c not in walls]
    walls.update(r.sample(roads, r.randint(0, 4)))  # parked cars, roadworks
    return walls


def barriers(r):
    walls, x = set(), r.randint(1, 3)
    side = r.random() < 0.5
    serpentine = r.random() < 0.5
    while x < N - 1:
        size = r.choice([1, 1, 2, 3])
        if serpentine:
            gap = 0 if side else N - size
            side = not side
        else:
            gap = r.randint(0, N - size)
        walls.update((x, y) for y in range(N) if not gap <= y < gap + size)
        x += r.randint(2, 4)
    return walls


def pillars(r):
    sx, sy = r.randint(2, 4), r.randint(2, 4)
    ox, oy = r.randrange(sx), r.randrange(sy)
    keep = r.uniform(0.7, 1.0)
    return {(x, y) for x, y in CELLS
            if x % sx == ox and y % sy == oy and r.random() < keep}


def aisles(r):
    walls = set()
    step, first = r.choice([2, 3, 3, 4]), r.randint(1, 2)
    lo, hi = r.randint(0, 2), r.randint(9, 11)
    cross = set(r.sample(range(lo, hi + 1), r.randint(1, 3)))
    for x in range(first, N, step):
        walls.update((x, y) for y in range(lo, hi + 1) if y not in cross)
    return walls


def cave(r):
    density = r.uniform(0.36, 0.47)
    walls = {c for c in CELLS if r.random() < density}
    for _ in range(r.randint(1, 3)):
        new = set()
        for x, y in CELLS:
            count = sum((x + i, y + j) in walls
                        for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)
            if count >= 5 or (count == 4 and (x, y) in walls):
                new.add((x, y))
        walls = new
    return walls


def hybrid(r):
    a, b = r.sample([scatter, furniture, rooms, maze, streets,
                     barriers, pillars, aisles, cave], 2)
    wa, wb = a(r), b(r)
    cut = r.randint(4, 8)
    return {c for c in wa if c[0] < cut} | {c for c in wb if c[0] >= cut}


FAMILIES = [open_space, scatter, furniture, rooms, maze, streets,
            barriers, pillars, aisles, cave, hybrid]


def transform(r, walls):
    fx, fy, swap = (r.random() < 0.5 for _ in range(3))
    out = set()
    for x, y in walls:
        if fx:
            x = N - 1 - x
        if fy:
            y = N - 1 - y
        out.add((y, x) if swap else (x, y))
    return out


# ---------- start, goal, people, noise ----------

def pick_goal(r, start, dist):
    options = [c for c in dist if manhattan(c, start) >= 6]
    if not options:
        return None
    mode = r.random()
    if mode < 0.3:  # long routes
        options.sort(key=lambda c: (-dist[c], c))
        options = options[:max(1, len(options) // 5)]
    elif mode < 0.55:  # routes needing the largest detours
        options.sort(key=lambda c: (manhattan(c, start) - dist[c], c))
        options = options[:max(1, len(options) // 5)]
    return r.choice(options)


def place_agents(r, walls, start, goal, dist, parent):
    free = [c for c in CELLS
            if c not in walls and c != goal and manhattan(c, start) > 2]
    count = min(r.randint(0, 8), len(free))
    if count == 0:
        return []
    mode = r.choice(["uniform", "route", "crowd", "goal"])
    if mode == "uniform":
        return r.sample(free, count)
    if mode == "route":
        focus, c = [], goal
        while c is not None:
            focus.append(c)
            c = parent[c]
    elif mode == "crowd":
        focus = [r.choice(free)]
    else:
        focus = [goal]
    spread = r.uniform(0.5, 3.0)
    ranked = sorted(free, key=lambda c: min(manhattan(c, f) for f in focus)
                    + r.uniform(0, 2 * spread))
    chosen = ranked[:count]
    r.shuffle(chosen)
    return chosen


def pick_noise(r):
    u = r.random()
    if u < 0.15:
        return 0.0
    if u < 0.25:
        return 0.05
    return round(r.uniform(0.0, 0.05), 4)


def make_scenario(r, family):
    while True:
        walls = transform(r, family(r))
        free = [c for c in CELLS if c not in walls]
        if len(free) < 20:
            continue
        for _ in range(10):
            start = r.choice(free)
            dist, parent = bfs(walls, start)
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
    try:
        seed, count = int(sys.argv[1]), int(sys.argv[2])
    except ValueError:
        sys.exit("SEED and COUNT must be integers")
    if count < 0:
        sys.exit("COUNT must not be negative")

    r = random.Random(seed)
    scenarios, seen, bag = [], set(), []
    while len(scenarios) < count:
        if not bag:  # shuffled bag keeps the layout families balanced
            bag = FAMILIES[:]
            r.shuffle(bag)
        scenario = make_scenario(r, bag.pop())
        key = json.dumps([scenario["walls"], scenario["start"], scenario["goal"]])
        if key in seen:
            continue
        seen.add(key)
        scenarios.append(scenario)
    print(json.dumps(scenarios))


if __name__ == "__main__":
    main()

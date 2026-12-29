import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbors(c):
    for dx, dy in DIRS:
        x, y = c[0] + dx, c[1] + dy
        if 0 <= x < N and 0 <= y < N:
            yield x, y


def bfs(walls, start):
    """Return a parent map for every cell reachable from start."""
    parent = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for nxt in neighbors(cell):
            if nxt not in walls and nxt not in parent:
                parent[nxt] = cell
                queue.append(nxt)
    return parent


def rect(x, y, w, h):
    return {(i, j) for i in range(x, x + w) for j in range(y, y + h)
            if 0 <= i < N and 0 <= j < N}


def open_field(r):
    walls = set()
    for _ in range(r.randint(0, 6)):
        walls.add(r.choice(CELLS))
    return walls


def scatter(r):
    density = r.uniform(0.08, 0.32)
    return {c for c in CELLS if r.random() < density}


def clutter(r):
    walls = set()
    for _ in range(r.randint(4, 10)):
        walls |= rect(r.randrange(N), r.randrange(N),
                      r.randint(1, 3), r.randint(1, 3))
    return walls


def rooms(r):
    """Recursively split the space, leaving a doorway in every partition."""
    walls, doors = set(), set()

    def split(x0, y0, x1, y1, depth):
        options = []
        if x1 - x0 >= 4:
            options.append(0)
        if y1 - y0 >= 4:
            options.append(1)
        if not options or depth == 0:
            return
        axis = r.choice(options)
        lo, hi = (x0, x1) if axis == 0 else (y0, y1)
        a, b = (y0, y1) if axis == 0 else (x0, x1)
        cut = r.randint(lo + 2, hi - 2)
        line = [(cut, i) if axis == 0 else (i, cut) for i in range(a, b + 1)]
        walls.update(line)
        first = r.randrange(len(line))
        width = r.choice((1, 1, 2))
        doors.update(line[first:first + width])
        if axis == 0:
            split(x0, y0, cut - 1, y1, depth - 1)
            split(cut + 1, y0, x1, y1, depth - 1)
        else:
            split(x0, y0, x1, cut - 1, depth - 1)
            split(x0, cut + 1, x1, y1, depth - 1)

    split(0, 0, N - 1, N - 1, r.randint(2, 4))
    # Keep the cells on both sides of each doorway clear.
    clear = set(doors)
    for door in doors:
        sides = list(neighbors(door))
        for dx, dy in ((1, 0), (0, 1)):
            pair = [(door[0] - dx, door[1] - dy), (door[0] + dx, door[1] + dy)]
            if all(p in sides and p not in walls for p in pair):
                clear.update(pair)
    return walls - clear


def maze(r):
    walls = set(CELLS)
    off = (r.randint(0, 1), r.randint(0, 1))
    first = (off[0], off[1])
    stack, seen = [first], {first}
    walls.discard(first)
    while stack:
        x, y = stack[-1]
        nxt = [(x + 2 * dx, y + 2 * dy, dx, dy) for dx, dy in DIRS
               if 0 <= x + 2 * dx < N and 0 <= y + 2 * dy < N
               and (x + 2 * dx, y + 2 * dy) not in seen]
        if not nxt:
            stack.pop()
            continue
        nx, ny, dx, dy = r.choice(nxt)
        walls.discard((x + dx, y + dy))
        walls.discard((nx, ny))
        seen.add((nx, ny))
        stack.append((nx, ny))
    braid = r.uniform(0.08, 0.35)
    return {c for c in sorted(walls) if r.random() > braid}


def city_blocks(r):
    walls = set()
    x = r.randint(0, 2)
    widths = []
    while x < N:
        w = r.randint(2, 3)
        widths.append((x, w))
        x += w + r.randint(1, 2)
    y = r.randint(0, 2)
    while y < N:
        h = r.randint(2, 3)
        for bx, w in widths:
            if r.random() < 0.85:
                walls |= rect(bx, y, w, h)
        y += h + r.randint(1, 2)
    for _ in range(r.randint(0, 5)):
        walls.add(r.choice(CELLS))
    return walls


def corridors(r):
    walls = set()
    y = r.randint(1, 3)
    while y < N - 1:
        row = {(x, y) for x in range(N)}
        for _ in range(r.randint(1, 2)):
            gap = r.randrange(N)
            row -= {(gap, y), (gap + r.choice((0, 1)), y)}
        walls |= row
        y += r.randint(2, 4)
    for _ in range(r.randint(0, 8)):
        walls.add(r.choice(CELLS))
    return walls


def traps(r):
    """U and L shaped dead ends that defeat greedy navigation."""
    walls = set()
    for _ in range(r.randint(2, 4)):
        x, y = r.randint(0, 8), r.randint(0, 8)
        w, h = r.randint(3, 6), r.randint(3, 6)
        sides = [rect(x, y, w, 1), rect(x, y + h - 1, w, 1),
                 rect(x, y, 1, h), rect(x + w - 1, y, 1, h)]
        for side in r.sample(sides, r.randint(2, 3)):
            walls |= side
    return walls


def bottleneck(r):
    line = r.randint(4, 7)
    thick = r.randint(1, 2)
    walls = rect(line, 0, thick, N)
    for gap in r.sample(range(N), r.choice((1, 1, 2))):
        walls -= rect(line, gap, thick, 1)
    for _ in range(r.randint(0, 14)):
        c = r.choice(CELLS)
        if not line - 1 <= c[0] <= line + thick:
            walls.add(c)
    return walls


def transform(r, walls):
    if r.random() < 0.5:
        walls = {(y, x) for x, y in walls}
    if r.random() < 0.5:
        walls = {(N - 1 - x, y) for x, y in walls}
    if r.random() < 0.5:
        walls = {(x, N - 1 - y) for x, y in walls}
    return walls


def endpoints(r, walls):
    free = [c for c in CELLS if c not in walls]
    if len(free) < 30:
        return None
    hard = r.random() < 0.6
    for _ in range(30):
        start = r.choice(free)
        parent = bfs(walls, start)
        goals = [c for c in sorted(parent) if dist(start, c) >= 6]
        if not goals:
            continue
        if hard:
            def length(cell):
                steps = 0
                while parent[cell] is not None:
                    cell = parent[cell]
                    steps += 1
                return steps
            goals.sort(key=length, reverse=True)
            goals = goals[:max(1, len(goals) // 4)]
        goal = r.choice(goals)
        path = []
        cell = goal
        while cell is not None:
            path.append(cell)
            cell = parent[cell]
        return start, goal, parent, path
    return None


def place_agents(r, start, goal, reachable, path):
    pool = [c for c in sorted(reachable) if dist(c, start) > 2 and c != goal]
    near = set(path)
    for c in path:
        near.update(neighbors(c))
    near_pool = [c for c in pool if c in near]
    count = min(r.randint(0, 8), len(pool))
    agents = []
    while len(agents) < count:
        source = near_pool if near_pool and r.random() < 0.6 else pool
        agent = r.choice(source)
        pool.remove(agent)
        if agent in near_pool:
            near_pool.remove(agent)
        agents.append(agent)
    return agents


def scenario(r, layout):
    while True:
        walls = transform(r, layout(r))
        found = endpoints(r, walls)
        if found:
            break
    start, goal, reachable, path = found
    noise = 0.0 if r.random() < 0.2 else round(r.uniform(0, 0.05), 4)
    return {
        "walls": sorted(walls),
        "start": start,
        "goal": goal,
        "agents": place_agents(r, start, goal, reachable, path),
        "noise": noise,
    }


def main():
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    r = random.Random(seed)
    layouts = [open_field, scatter, clutter, rooms, maze,
               city_blocks, corridors, traps, bottleneck]
    deck, result = [], []
    for _ in range(count):
        if not deck:
            deck = layouts[:]
            r.shuffle(deck)
        result.append(scenario(r, deck.pop()))
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()

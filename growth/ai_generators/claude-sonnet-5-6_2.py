import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def inside(x, y):
    return 0 <= x < N and 0 <= y < N


def bfs(walls, source):
    dist = {source: 0}
    queue = deque([source])
    while queue:
        x, y = queue.popleft()
        for dx, dy in STEPS:
            c = (x + dx, y + dy)
            if inside(*c) and c not in walls and c not in dist:
                dist[c] = dist[(x, y)] + 1
                queue.append(c)
    return dist


def open_plaza(r):
    return set(r.sample(CELLS, r.randint(0, 10)))


def scatter(r):
    density = r.uniform(0.1, 0.3)
    return {c for c in CELLS if r.random() < density}


def blocks(r):
    walls = set()
    for _ in range(r.randint(4, 10)):
        x, y = r.randrange(N), r.randrange(N)
        w, h = r.randint(1, 3), r.randint(1, 3)
        walls |= {(i, j) for i in range(x, x + w) for j in range(y, y + h) if inside(i, j)}
    return walls


def rooms(r):
    walls, doors = set(), set()

    def divide(x0, y0, x1, y1, depth):
        options = []
        if x1 - x0 >= 4:
            options.append(0)
        if y1 - y0 >= 4:
            options.append(1)
        if not options or depth >= 4:
            return
        axis = r.choice(options)
        lo, hi = (x0, x1) if axis == 0 else (y0, y1)
        a, b = (y0, y1) if axis == 0 else (x0, x1)
        cut = r.randint(lo + 2, hi - 2)
        line = [(cut, i) if axis == 0 else (i, cut) for i in range(a, b + 1)]
        walls.update(line)
        for _ in range(r.choice((1, 1, 2))):
            i = r.randrange(len(line))
            for x, y in line[i:i + r.choice((1, 2))]:
                # Clear both sides so later walls cannot seal the door.
                dx, dy = (1, 0) if axis == 0 else (0, 1)
                doors.update({(x, y), (x + dx, y + dy), (x - dx, y - dy)})
        if axis == 0:
            divide(x0, y0, cut - 1, y1, depth + 1)
            divide(cut + 1, y0, x1, y1, depth + 1)
        else:
            divide(x0, y0, x1, cut - 1, depth + 1)
            divide(x0, cut + 1, x1, y1, depth + 1)

    divide(0, 0, N - 1, N - 1, 0)
    return walls - doors


def hallway(r):
    width = r.choice((1, 2, 3))
    top = r.randint(3, 8 - width)
    walls = set()
    for wall_y, ys in ((top, range(0, top)), (top + width + 1, range(top + width + 2, N))):
        walls |= {(x, wall_y) for x in range(N)}
        x = r.randint(3, 4)
        edges = [-1]
        while x < N - 2:
            walls |= {(x, y) for y in ys}
            edges.append(x)
            x += r.randint(3, 5)
        edges.append(N)
        for a, b in zip(edges, edges[1:]):
            walls.discard((r.randint(a + 1, b - 1), wall_y))
    return walls


def streets(r):
    def road_lines():
        lines, i = set(), r.randint(0, 2)
        while i < N:
            width = r.choice((1, 1, 2))
            lines.update(range(i, i + width))
            i += width + r.randint(2, 4)
        return lines

    xs, ys = road_lines(), road_lines()
    walls = {(x, y) for x, y in CELLS if x not in xs and y not in ys}
    for c in r.sample(CELLS, r.randint(4, 16)):
        walls.symmetric_difference_update({c})
    return walls


def maze(r):
    walls = set(CELLS)
    first = (r.randrange(0, N, 2), r.randrange(0, N, 2))
    stack, seen = [first], {first}
    walls.discard(first)
    while stack:
        x, y = stack[-1]
        nexts = [(x + 2 * dx, y + 2 * dy, dx, dy) for dx, dy in STEPS
                 if inside(x + 2 * dx, y + 2 * dy) and (x + 2 * dx, y + 2 * dy) not in seen]
        if not nexts:
            stack.pop()
            continue
        nx, ny, dx, dy = r.choice(nexts)
        walls -= {(x + dx, y + dy), (nx, ny)}
        seen.add((nx, ny))
        stack.append((nx, ny))
    # The last row and column lie outside the maze lattice.
    walls -= {c for c in CELLS if N - 1 in c and r.random() < 0.6}
    braid = r.uniform(0.05, 0.35)
    return {c for c in sorted(walls) if r.random() > braid}


def barriers(r):
    walls = set()
    x = r.randint(1, 3)
    while x < N - 1:
        line = {(x, y) for y in range(N)}
        for _ in range(r.choice((1, 1, 2))):
            gap, size = r.randrange(N), r.randint(1, 3)
            line -= {(x, y) for y in range(gap, gap + size)}
        walls |= line
        x += r.randint(2, 4)
    return walls


def traps(r):
    walls = set()
    for _ in range(r.randint(1, 3)):
        w, h = r.randint(3, 7), r.randint(3, 6)
        x, y = r.randint(0, N - w), r.randint(0, N - h)
        shape = {(i, j) for i in range(x, x + w) for j in range(y, y + h)
                 if i in (x, x + w - 1) or j == y}
        if r.random() < 0.5:
            shape = {(j, i) for i, j in shape}
        if r.random() < 0.5:
            shape = {(N - 1 - i, N - 1 - j) for i, j in shape}
        walls |= shape
    return walls


def cave(r):
    walls = {c for c in CELLS if r.random() < 0.42}
    for _ in range(r.randint(1, 3)):
        walls = {(x, y) for x, y in CELLS
                 if sum((not inside(x + i, y + j)) or (x + i, y + j) in walls
                        for i in (-1, 0, 1) for j in (-1, 0, 1)) >= 5}
    return walls


def diagonals(r):
    walls = set()
    for _ in range(r.randint(3, 7)):
        x, y = r.randrange(N), r.randrange(N)
        dx, dy = r.choice((-1, 1)), r.choice((-1, 1))
        for i in range(r.randint(3, 6)):
            if inside(x + i * dx, y + i * dy):
                walls.add((x + i * dx, y + i * dy))
    return walls


FAMILIES = [open_plaza, scatter, blocks, rooms, hallway, streets,
            maze, barriers, traps, cave, diagonals]


def transform(r, walls):
    if r.random() < 0.5:
        walls = {(y, x) for x, y in walls}
    if r.random() < 0.5:
        walls = {(N - 1 - x, y) for x, y in walls}
    if r.random() < 0.5:
        walls = {(x, N - 1 - y) for x, y in walls}
    return walls


def pick_endpoints(r, walls):
    free = [c for c in CELLS if c not in walls]
    for _ in range(30):
        if not free:
            break
        start = r.choice(free)
        dist = bfs(walls, start)
        goals = sorted(c for c in dist if manhattan(start, c) >= 6)
        if goals and len(dist) >= len(free) * 0.5:
            if r.random() < 0.35:
                goals.sort(key=lambda c: dist[c], reverse=True)
                goals = goals[:max(1, len(goals) // 5)]
            return start, r.choice(goals), dist
    return None


def place_agents(r, start, goal, dist):
    candidates = sorted(c for c in dist if manhattan(start, c) > 2 and c != goal)
    count = min(r.randint(0, 8), len(candidates))
    # Cells on a near-shortest route make encounters with people likely.
    to_goal = bfs({c for c in CELLS if c not in dist}, goal)
    route = [c for c in candidates if dist[c] + to_goal[c] <= dist[goal] + 2]
    near = r.sample(route, min(len(route), r.randint(0, count)))
    rest = [c for c in candidates if c not in near]
    return near + r.sample(rest, count - len(near))


def scenario(r, family):
    while True:
        walls = transform(r, family(r))
        ends = pick_endpoints(r, walls)
        if ends:
            break
    start, goal, dist = ends
    noise = 0.0 if r.random() < 0.15 else round(r.uniform(0.0, 0.05), 4)
    return {
        "walls": [list(c) for c in sorted(walls)],
        "start": list(start),
        "goal": list(goal),
        "agents": [list(c) for c in place_agents(r, start, goal, dist)],
        "noise": noise,
    }


def main():
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    r = random.Random(seed)
    order, result = [], []
    for _ in range(count):
        if not order:
            order = r.sample(FAMILIES, len(FAMILIES))
        result.append(scenario(r, order.pop()))
    print(json.dumps(result))


if __name__ == "__main__":
    main()

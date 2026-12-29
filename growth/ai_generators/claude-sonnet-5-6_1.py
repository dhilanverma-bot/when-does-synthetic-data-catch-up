import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def inside(x, y):
    return 0 <= x < N and 0 <= y < N


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def open_field(rng):
    density = rng.uniform(0.0, 0.15)
    return {c for c in CELLS if rng.random() < density}


def clutter(rng):
    density = rng.uniform(0.18, 0.35)
    return {c for c in CELLS if rng.random() < density}


def blobs(rng):
    walls = set()
    for _ in range(rng.randint(3, 8)):
        x, y = rng.randrange(N), rng.randrange(N)
        for _ in range(rng.randint(3, 10)):
            walls.add((x, y))
            dx, dy = rng.choice(DIRS)
            if inside(x + dx, y + dy):
                x, y = x + dx, y + dy
    return walls


def rooms(rng):
    walls, doors = set(), set()

    def split(x0, y0, x1, y1, depth):
        options = []
        if x1 - x0 >= 4:
            options.append("x")
        if y1 - y0 >= 4:
            options.append("y")
        if not options or depth >= 4 or (depth >= 2 and rng.random() < 0.3):
            return
        axis = rng.choice(options)
        if axis == "x":
            cut = rng.randint(x0 + 2, x1 - 2)
            line = [(cut, y) for y in range(y0, y1 + 1)]
            step = (1, 0)
        else:
            cut = rng.randint(y0 + 2, y1 - 2)
            line = [(x, cut) for x in range(x0, x1 + 1)]
            step = (0, 1)
        walls.update(line)
        for x, y in rng.sample(line, rng.randint(1, 2)):
            doors.update([(x, y), (x + step[0], y + step[1]),
                          (x - step[0], y - step[1])])
        if axis == "x":
            split(x0, y0, cut - 1, y1, depth + 1)
            split(cut + 1, y0, x1, y1, depth + 1)
        else:
            split(x0, y0, x1, cut - 1, depth + 1)
            split(x0, cut + 1, x1, y1, depth + 1)

    split(0, 0, N - 1, N - 1, 0)
    return walls - doors


def maze(rng):
    free = {(0, 0)}
    stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        nexts = [(x + 2 * dx, y + 2 * dy, x + dx, y + dy) for dx, dy in DIRS
                 if inside(x + 2 * dx, y + 2 * dy)
                 and (x + 2 * dx, y + 2 * dy) not in free]
        if not nexts:
            stack.pop()
            continue
        nx, ny, mx, my = rng.choice(nexts)
        free.update([(nx, ny), (mx, my)])
        stack.append((nx, ny))
    loops = rng.uniform(0.1, 0.5)
    return {c for c in CELLS if c not in free and rng.random() > loops}


def city(rng):
    def streets():
        lines, pos = set(), rng.randint(0, 2)
        while pos < N:
            width = rng.randint(1, 2)
            lines.update(range(pos, pos + width))
            pos += width + rng.randint(2, 4)
        return lines

    xs, ys = streets(), streets()
    walls = {(x, y) for x, y in CELLS if x not in xs and y not in ys}
    walls = {c for c in walls if rng.random() > 0.06}
    for c in CELLS:
        if rng.random() < 0.04:
            walls.add(c)  # parked cars, street furniture
    return walls


def corridors(rng):
    walls, x = set(), rng.randint(1, 3)
    while x < N - 1:
        gaps = rng.sample(range(N), rng.randint(1, 3))
        walls.update((x, y) for y in range(N) if y not in gaps)
        x += rng.randint(2, 4)
    return walls


def traps(rng):
    walls = set()
    for _ in range(rng.randint(1, 3)):
        w, h = rng.randint(4, 7), rng.randint(3, 6)
        x0, y0 = rng.randint(0, N - w), rng.randint(0, N - h)
        shape = {(x, y0) for x in range(x0, x0 + w)}
        for y in range(y0, y0 + h):
            shape.update([(x0, y), (x0 + w - 1, y)])
        walls |= shape
    return walls


def transform(rng, walls):
    swap, fx, fy = (rng.random() < 0.5 for _ in range(3))
    out = set()
    for x, y in walls:
        if swap:
            x, y = y, x
        out.add((N - 1 - x if fx else x, N - 1 - y if fy else y))
    return out


def component(start, walls):
    seen = {start}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in DIRS:
            c = (x + dx, y + dy)
            if inside(*c) and c not in walls and c not in seen:
                seen.add(c)
                queue.append(c)
    return seen


def scenario(rng, style):
    while True:
        walls = transform(rng, style(rng))
        free = [c for c in CELLS if c not in walls]
        if len(free) < 2:
            continue
        start = rng.choice(free)
        reach = component(start, walls)
        goals = sorted(c for c in reach if dist(start, c) >= 6)
        if not goals:
            continue
        goal = rng.choice(goals)
        spots = [c for c in free if dist(start, c) > 2 and c != goal]
        # Prefer people who can actually get in the robot's way.
        near = [c for c in spots if c in reach]
        count = min(rng.randint(0, 8), len(near))
        agents = rng.sample(near, count)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(c) for c in agents],
            "noise": 0.0 if rng.random() < 0.15 else round(rng.uniform(0, 0.05), 4),
        }


def main():
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    rng = random.Random(seed)
    styles = [open_field, clutter, blobs, rooms, maze, city, corridors, traps]
    deck, result = [], []
    for _ in range(count):
        if not deck:
            deck = styles[:]
            rng.shuffle(deck)
        result.append(scenario(rng, deck.pop()))
    print(json.dumps(result))


if __name__ == "__main__":
    main()

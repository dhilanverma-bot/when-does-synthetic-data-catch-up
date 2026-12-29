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


def distances(start, walls):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        c = queue.popleft()
        for n in neighbors(c):
            if n not in walls and n not in dist:
                dist[n] = dist[c] + 1
                queue.append(n)
    return dist


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def rect(x, y, w, h):
    return {(i, j) for i in range(x, x + w) for j in range(y, y + h)
            if 0 <= i < N and 0 <= j < N}


def open_field(r):
    return set(r.sample(CELLS, r.randint(0, 10)))


def clutter(r):
    density = r.uniform(0.12, 0.32)
    return {c for c in CELLS if r.random() < density}


def blobs(r):
    walls = set()
    for _ in range(r.randint(3, 8)):
        walls |= rect(r.randrange(N), r.randrange(N), r.randint(1, 4), r.randint(1, 4))
    return walls


def rooms(r):
    walls = set()

    def split(x0, y0, x1, y1, depth):
        choices = []
        if x1 - x0 >= 4:
            choices.append("v")
        if y1 - y0 >= 4:
            choices.append("h")
        if not choices or depth == 0:
            return
        if r.choice(choices) == "v":
            cut = r.randint(x0 + 2, x1 - 2)
            line = [(cut, y) for y in range(y0, y1 + 1)]
            split(x0, y0, cut - 1, y1, depth - 1)
            split(cut + 1, y0, x1, y1, depth - 1)
        else:
            cut = r.randint(y0 + 2, y1 - 2)
            line = [(x, cut) for x in range(x0, x1 + 1)]
            split(x0, y0, x1, cut - 1, depth - 1)
            split(x0, cut + 1, x1, y1, depth - 1)
        walls.update(line)
        # Doors are cleared after all walls are placed.
        doors.extend(r.sample(line, r.choice((1, 1, 2))))

    doors = []
    split(0, 0, N - 1, N - 1, r.randint(2, 4))
    for d in doors:
        walls.discard(d)
        # Keep both sides of the doorway passable.
        sides = list(neighbors(d))
        horizontal = [s for s in sides if s[1] == d[1]]
        vertical = [s for s in sides if s[0] == d[0]]
        across = horizontal if sum(s in walls for s in vertical) >= sum(s in walls for s in horizontal) else vertical
        walls.difference_update(across)
    return walls


def maze(r):
    walls = set(CELLS)
    first = (r.randrange(0, N, 2), r.randrange(0, N, 2))
    walls.discard(first)
    stack = [first]
    while stack:
        x, y = stack[-1]
        options = [(x + dx, y + dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                   if (x + dx, y + dy) in walls and 0 <= x + dx < N and 0 <= y + dy < N]
        if not options:
            stack.pop()
            continue
        nx, ny = r.choice(options)
        walls.discard((nx, ny))
        walls.discard(((x + nx) // 2, (y + ny) // 2))
        stack.append((nx, ny))
    # Open extra passages to create loops and wider areas.
    extra = r.uniform(0.1, 0.45)
    return {c for c in walls if r.random() > extra}


def city_blocks(r):
    def bands():
        result, pos = [], r.randint(0, 2)
        while pos < N:
            size = r.randint(2, 4)
            result.append((pos, min(size, N - pos)))
            pos += size + r.randint(1, 2)
        return result

    walls = set()
    xs, ys = bands(), bands()
    for x, w in xs:
        for y, h in ys:
            if r.random() < 0.88:
                walls |= rect(x, y, w, h)
    # Parked obstacles on the streets.
    free = [c for c in CELLS if c not in walls]
    walls.update(r.sample(free, r.randint(0, 5)))
    return walls


def corridors(r):
    walls = set()
    y = r.randint(1, 3)
    while y < N - 1:
        line = [(x, y) for x in range(N)]
        walls.update(line)
        walls.difference_update(r.sample(line, r.randint(1, 3)))
        y += r.randint(2, 4)
    free = [c for c in CELLS if c not in walls]
    walls.update(r.sample(free, r.randint(0, 8)))
    return walls


def traps(r):
    walls = set()
    for _ in range(r.randint(2, 4)):
        w, h = r.randint(3, 6), r.randint(3, 6)
        x, y = r.randint(0, N - w), r.randint(0, N - h)
        sides = [rect(x, y, w, 1), rect(x, y + h - 1, w, 1),
                 rect(x, y, 1, h), rect(x + w - 1, y, 1, h)]
        r.shuffle(sides)
        walls |= sides[0] | sides[1] | sides[2]
    return walls


def bottleneck(r):
    cut = r.randint(3, 8)
    walls = rect(cut, 0, r.randint(1, 2), N)
    for gap in r.sample(range(N), r.randint(1, 2)):
        walls -= {(x, gap) for x in range(N)}
    free = [c for c in CELLS if c not in walls and abs(c[0] - cut) > 2]
    walls.update(r.sample(free, r.randint(0, min(14, len(free)))))
    return walls


def pillars(r):
    step_x, step_y = r.randint(2, 4), r.randint(2, 4)
    size = r.randint(1, max(1, min(step_x, step_y) - 1))
    walls = set()
    for x in range(r.randint(0, 2), N, step_x):
        for y in range(r.randint(0, 1), N, step_y):
            if r.random() < 0.85:
                walls |= rect(x, y, size, size)
    return walls


def transform(r, walls):
    if r.random() < 0.5:
        walls = {(y, x) for x, y in walls}
    if r.random() < 0.5:
        walls = {(N - 1 - x, y) for x, y in walls}
    if r.random() < 0.5:
        walls = {(x, N - 1 - y) for x, y in walls}
    return walls


FAMILIES = [open_field, clutter, blobs, rooms, maze,
            city_blocks, corridors, traps, bottleneck, pillars]


def scenario(r, family):
    while True:
        walls = transform(r, family(r))
        free = [c for c in CELLS if c not in walls]
        if len(free) < 30:
            continue
        start = r.choice(free)
        dist = distances(start, walls)
        goals = sorted(c for c in dist if manhattan(start, c) >= 6)
        if not goals:
            continue
        if r.random() < 0.4:
            # Favor hard goals: long paths and large detours.
            goals.sort(key=lambda c: (dist[c] + 2 * (dist[c] - manhattan(start, c)), c))
            goals = goals[-max(1, len(goals) // 5):]
        goal = r.choice(goals)

        spots = sorted(c for c in dist if manhattan(start, c) > 2 and c != goal)
        count = min(r.randint(0, 8), len(spots))
        agents = r.sample(spots, count)
        if agents and r.random() < 0.5:
            # Put some people near a shortest route to force interactions.
            to_goal = distances(goal, walls)
            route = [c for c in spots if dist[c] + to_goal[c] <= dist[goal] + 2]
            picked = r.sample(route, min(len(route), (count + 1) // 2))
            rest = [c for c in spots if c not in picked]
            agents = picked + r.sample(rest, count - len(picked))

        noise = 0.0 if r.random() < 0.2 else round(r.uniform(0.0, 0.05), 4)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(a) for a in agents],
            "noise": noise,
        }


def main():
    seed, count = int(sys.argv[1]), int(sys.argv[2])
    r = random.Random(seed)
    order = []
    while len(order) < count:
        batch = FAMILIES[:]
        r.shuffle(batch)
        order.extend(batch)
    print(json.dumps([scenario(r, f) for f in order[:max(0, count)]]))


if __name__ == "__main__":
    main()

import json
import random
import sys
from collections import deque

N = 12
CELLS = [(x, y) for x in range(N) for y in range(N)]


def neighbors(c):
    x, y = c
    for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if 0 <= a < N and 0 <= b < N:
            yield a, b


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def open_space(r):
    return set(r.sample(CELLS, r.randint(0, 12)))


def clutter(r):
    density = r.uniform(0.12, 0.35)
    return {c for c in CELLS if r.random() < density}


def blocks(r):
    """Rectangular buildings, leaving irregular streets and plazas."""
    walls = set()
    for _ in range(r.randint(4, 10)):
        w, h = r.randint(1, 4), r.randint(1, 4)
        x, y = r.randrange(N), r.randrange(N)
        walls |= {(a, b) for a, b in CELLS if x <= a < x + w and y <= b < y + h}
    return walls


def streets(r):
    """A city grid with random street spacing and some road closures."""
    def lines():
        result, p = set(), r.randint(0, 2)
        while p < N:
            width = r.choice((1, 1, 2))
            result.update(range(p, p + width))
            p += width + r.randint(2, 4)
        return result

    xs, ys = lines(), lines()
    walls = {(x, y) for x, y in CELLS if x not in xs and y not in ys}
    free = [c for c in CELLS if c not in walls]
    walls |= set(r.sample(free, r.randint(0, 5)))
    return walls


def rooms(r):
    """Recursive room division with doorways."""
    walls, doors = set(), set()

    def split(x0, x1, y0, y1, depth):
        options = []
        if x1 - x0 >= 4:
            options.append(0)
        if y1 - y0 >= 4:
            options.append(1)
        if not options or depth == 0:
            return
        axis = r.choice(options)
        low, high = (x0, x1) if axis == 0 else (y0, y1)
        other = range(y0, y1 + 1) if axis == 0 else range(x0, x1 + 1)
        p = r.randint(low + 2, high - 2)
        line = [(p, q) if axis == 0 else (q, p) for q in other]
        walls.update(line)
        width = r.choice((1, 1, 2))
        i = r.randrange(len(line) - width + 1)
        for x, y in line[i:i + width]:
            # Keep both sides of the door clear of later walls.
            doors.add((x, y))
            doors.update([(x - 1, y), (x + 1, y)] if axis == 0
                         else [(x, y - 1), (x, y + 1)])
        if axis == 0:
            split(x0, p - 1, y0, y1, depth - 1)
            split(p + 1, x1, y0, y1, depth - 1)
        else:
            split(x0, x1, y0, p - 1, depth - 1)
            split(x0, x1, p + 1, y1, depth - 1)

    split(0, N - 1, 0, N - 1, r.randint(2, 4))
    return walls - doors


def maze(r):
    """Depth-first maze with extra openings to create loops."""
    free = {(0, 0)}
    stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        options = [(a, b) for a, b in ((x + 2, y), (x - 2, y), (x, y + 2), (x, y - 2))
                   if 0 <= a < N and 0 <= b < N and (a, b) not in free]
        if options:
            a, b = r.choice(options)
            free.update([(a, b), ((x + a) // 2, (y + b) // 2)])
            stack.append((a, b))
        else:
            stack.pop()
    walls = [c for c in CELLS if c not in free]
    opened = r.sample(walls, int(len(walls) * r.uniform(0.1, 0.45)))
    return set(walls) - set(opened)


def barriers(r):
    """Long parallel walls with gaps: corridors, detours, bottlenecks."""
    walls = set()
    x = r.randint(1, 3)
    while x < N - 1:
        gap = r.randrange(N)
        width = r.choice((1, 2, 3))
        walls |= {(x, y) for y in range(N) if not gap <= y < gap + width}
        x += r.randint(2, 4)
    return walls


def traps(r):
    """U-shaped dead ends that punish greedy movement."""
    walls = set()
    for _ in range(r.randint(1, 3)):
        w, h = r.randint(4, 7), r.randint(3, 6)
        x, y = r.randint(0, N - w), r.randint(0, N - h)
        for a in range(x, x + w):
            walls.add((a, y + h - 1))
        for b in range(y, y + h):
            walls.update([(x, b), (x + w - 1, b)])
    return walls


FAMILIES = [open_space, clutter, blocks, streets, rooms, maze, barriers, traps]


def transform(walls, r):
    swap, fx, fy = (r.random() < 0.5 for _ in range(3))
    result = set()
    for x, y in walls:
        if swap:
            x, y = y, x
        result.add((N - 1 - x if fx else x, N - 1 - y if fy else y))
    return result


def path_lengths(start, walls):
    seen = {start: 0}
    queue = deque([start])
    while queue:
        c = queue.popleft()
        for n in neighbors(c):
            if n not in walls and n not in seen:
                seen[n] = seen[c] + 1
                queue.append(n)
    return seen


def scenario(family, r):
    while True:
        walls = transform(family(r), r)
        free = [c for c in CELLS if c not in walls]
        if len(free) < 20:
            continue
        start = r.choice(free)
        reach = path_lengths(start, walls)
        goals = sorted(c for c in reach if distance(start, c) >= 6)
        if not goals:
            continue
        # Sometimes favor goals that require long detours.
        if r.random() < 0.35:
            goals.sort(key=lambda c: (reach[c] - distance(start, c), reach[c]))
            goals = goals[-max(1, len(goals) // 5):]
        goal = r.choice(goals)

        spots = [c for c in free if c != goal and distance(start, c) > 2]
        count = min(r.randint(0, 8), len(spots))
        agents = r.sample(spots, count)
        # Sometimes place people near a shortest route to force interactions.
        if count and r.random() < 0.5:
            route = [goal]
            while route[-1] != start:
                c = route[-1]
                route.append(r.choice([n for n in neighbors(c)
                                       if reach.get(n) == reach[c] - 1]))
            near = set(route)
            for c in route:
                near.update(neighbors(c))
            busy = [c for c in spots if c in near]
            chosen = r.sample(busy, min(len(busy), r.randint(1, count)))
            rest = [c for c in spots if c not in chosen]
            agents = chosen + r.sample(rest, count - len(chosen))

        noise = 0.0 if r.random() < 0.15 else round(r.uniform(0, 0.05), 4)
        return {
            "walls": [list(c) for c in sorted(walls)],
            "start": list(start),
            "goal": list(goal),
            "agents": [list(c) for c in agents],
            "noise": noise,
        }


def main():
    r = random.Random(int(sys.argv[1]))
    count = int(sys.argv[2])
    order = []
    while len(order) < count:
        batch = FAMILIES[:]
        r.shuffle(batch)
        order.extend(batch)
    print(json.dumps([scenario(f, r) for f in order[:count]]))


if __name__ == "__main__":
    main()

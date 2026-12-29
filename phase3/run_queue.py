"""The 130 preregistered runs, ordered in seed blocks so that an interrupted queue stays balanced."""
for seed in range(10, 20):
    mixed = "abc"[seed % 3]
    for task in ["can", "square"]:
        print(task, "h100", "-", seed)
        for c in "abc":
            print(task, "h0", c, seed)
        print(task, "h50", mixed, seed)
        print(task, "t0", mixed, seed)
        if seed < 15:
            print(task, "h100raw", "-", seed)

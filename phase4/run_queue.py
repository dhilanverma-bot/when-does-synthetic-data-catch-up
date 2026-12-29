"""Prints the runs in priority order. usage: run_queue.py"""
for seed in range(20, 30):                      # core study first
    for task in ["can", "square"]:
        print(f"mlp {task} human - {seed}")
        for c in "abc":
            print(f"mlp {task} ctrl {c} {seed}")
for seed in range(20, 25):                      # one coverage ablation
    for task in ["can", "square"]:
        for c in "abc":
            print(f"mlp {task} noisy {c} {seed}")
for seed in range(20, 25):                      # second architecture
    for task in ["can", "square"]:
        print(f"rnn {task} human - {seed}")
        for c in "abc":
            print(f"rnn {task} ctrl {c} {seed}")

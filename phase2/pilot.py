"""Pilot (not used for any claim): can this pipeline learn from the human data, and how long does it take?"""
import sys, time
import torch
import bc, sim

torch.set_num_threads(1)
task, steps = sys.argv[1], int(sys.argv[2])
demos = sim.human_demos(task, "lagged")
t0 = time.time()
net = bc.train(demos, steps, seed=999)
t1 = time.time()
states = sim.initial_states(task, 20, seed=999)
score = bc.evaluate(net, sim.make(task), task, states, "lagged", 999)
print(task, steps, "success", score, "train s", round(t1 - t0), "eval s", round(time.time() - t1), flush=True)

import random
import unittest

import followup as f
import nav


class T(unittest.TestCase):
    def test_relabeled_path_reaches_its_new_goal(self):
        policy, rng = nav.Policy(random.Random(0)), random.Random(1)
        for _ in range(50):
            task = nav.make_task(rng)
            ok, traj = nav.rollout(policy, task, rng)
            path = f.relabel(task, traj, ok)
            if ok or not path:
                continue
            pos = task[2]
            for p, _, a in path:
                self.assertEqual(p, pos)
                q = (p[0] + nav.MOVES[a][0], p[1] + nav.MOVES[a][1])
                pos = q if nav.inside(q, task[0]) and q not in task[1] else p
            self.assertNotEqual(pos, task[2])

    def test_ranked_is_far_from_uniform(self):
        f.TV.clear()
        probs = f.ranked("failure", list(range(24)), {i: [i, 24] for i in range(24)})
        self.assertAlmostEqual(sum(probs), 1)
        self.assertGreater(f.TV[0], 0.3)


if __name__ == "__main__":
    unittest.main()

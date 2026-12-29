import random
import unittest

import nav


class TestNav(unittest.TestCase):
    def test_demo_reaches_goal(self):
        rng = random.Random(0)
        for _ in range(50):
            t = nav.make_task(rng)
            pos = t[2]
            for _, _, a in nav.demo(t):
                pos = (pos[0] + nav.MOVES[a][0], pos[1] + nav.MOVES[a][1])
                self.assertNotIn(pos, t[1])
            self.assertEqual(pos, t[3])

    def test_prune_removes_loops_and_stays_connected(self):
        rng = random.Random(1)
        p = nav.Policy(random.Random(2))
        for _ in range(300):
            t = nav.make_task(rng)
            ok, traj = nav.rollout(p, t, rng)
            cut = nav.prune(traj)
            spots = [s for s, _, _ in cut]
            self.assertEqual(len(spots), len(set(spots)))
            for (s, _, a), (nxt, _, _) in zip(cut, cut[1:]):
                self.assertEqual((s[0] + nav.MOVES[a][0], s[1] + nav.MOVES[a][1]), nxt)
            if ok:
                s, _, a = cut[-1]
                self.assertEqual((s[0] + nav.MOVES[a][0], s[1] + nav.MOVES[a][1]), t[3])

    def test_training_learns_one_action(self):
        p = nav.Policy(random.Random(0))
        for _ in range(200):
            p.step([0, 5, 9], 2)
        self.assertGreater(p.forward([0, 5, 9])[1][2], 0.9)


if __name__ == "__main__":
    unittest.main()

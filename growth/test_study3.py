import random
import unittest

import basketball as b
import exp4
import nav
import openworld as w


class TestStudy3(unittest.TestCase):
    def test_oracle_makes_shots(self):
        rng = random.Random(0)
        for _ in range(100):
            c = b.sample(rng)
            self.assertTrue(b.made(b.solve(c), c))

    def test_relabeled_shot_is_true(self):
        ctx = (5.0, 1.0, 0.03, 3.0)
        land = b.landing(9.5, ctx)
        self.assertTrue(b.made(9.5, (land,) + ctx[1:]))

    def test_flawed_verifier_picks(self):
        fails = [(d, str(d)) for d in (5, 1, 9, 3)]
        self.assertEqual([f[0] for f in exp4.choose(fails, 2, "near", random.Random(0))], [1, 3])
        self.assertEqual([f[0] for f in exp4.choose(fails, 2, "far", random.Random(0))], [9, 5])

    def test_planner_solves_static_scenes_and_scenes_replay(self):
        rng = random.Random(1)
        for _ in range(30):
            s = w.make_scene(rng, (0.2, "rooms", 0, 0.0))
            self.assertTrue(w.episode(s, None, rng, planner=True)[0])
        s = w.make_scene(rng, (0.2, "scatter", 8, 0.05))
        self.assertEqual(w.episode(s, None, rng, planner=True), w.episode(s, None, rng, planner=True))

    def test_inputs_fit_network(self):
        nav_n, nav.N_IN = nav.N_IN, w.N_IN
        try:
            s = w.make_scene(random.Random(2), (0.3, "scatter", 8, 0.05))
            w.episode(s, nav.Policy(random.Random(0)), random.Random(0))
        finally:
            nav.N_IN = nav_n


if __name__ == "__main__":
    unittest.main()

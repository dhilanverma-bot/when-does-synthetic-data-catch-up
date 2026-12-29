import random
import unittest

import exp2
import nav


class TestExp2(unittest.TestCase):
    def test_verifier_error_rates(self):
        rng = random.Random(0)
        self.assertTrue(all(exp2.accept(True, 0, 0, rng) for _ in range(100)))
        self.assertFalse(any(exp2.accept(False, 0, 0, rng) for _ in range(100)))
        rate = sum(exp2.accept(False, 0.25, 0, rng) for _ in range(20000)) / 20000
        self.assertAlmostEqual(rate, 0.25, delta=0.02)
        rate = sum(exp2.accept(True, 0, 0.5, rng) for _ in range(20000)) / 20000
        self.assertAlmostEqual(rate, 0.5, delta=0.02)

    def test_mutation_is_solvable_and_not_held_out(self):
        rng = random.Random(1)
        t = nav.make_task(rng)
        held = frozenset([t])
        for _ in range(100):
            m = exp2.mutate(t, rng, held)
            self.assertEqual(m[2:], t[2:])
            self.assertNotIn(m, held)
            self.assertTrue(nav.bfs(m))


if __name__ == "__main__":
    unittest.main()

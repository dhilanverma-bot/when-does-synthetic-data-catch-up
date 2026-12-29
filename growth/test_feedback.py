import random
import unittest

import feedback as f
from basketball import landing, solve


class T(unittest.TestCase):
    def test_labels(self):
        ctx = (5.0, 0.0, 0.02, 3.0)
        v, rng = solve(ctx), random.Random(0)
        self.assertIsNotNone(f.label("passfail", ctx, v, landing(v, ctx), rng))
        weak = v - 1.5
        self.assertIsNone(f.label("passfail", ctx, weak, landing(weak, ctx), rng))
        self.assertGreater(f.label("direction", ctx, weak, landing(weak, ctx), rng)[1], (weak - 10) / 3)
        x, _ = f.label("landing_0", ctx, v + 0.5, landing(v + 0.5, ctx), rng)
        self.assertAlmostEqual(x[0] * 3 + 5, landing(v + 0.5, ctx))


if __name__ == "__main__":
    unittest.main()

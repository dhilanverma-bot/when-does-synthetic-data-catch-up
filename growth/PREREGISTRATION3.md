# Third study: written before running it (21 Dec 2026)

All are small simulations. 10 seeds (200-209), paired by seed, 95% t intervals, no multiple-comparison correction. Anything not listed as a hypothesis is exploratory.

## S: systematic verifier errors (grid navigation, `exp4.py`)
Each round a verifier falsely accepts exactly round(rate x failures) failed attempts: chosen at random, or the failures ending nearest the goal ("near"), or farthest from it ("far"). Rates 0.1, 0.25, 0.5, with loop removal.
- **H5.** At equal rates, errors concentrated on one kind of failure change success differently from random errors (two-sided, rate 0.25, near vs random and far vs random).

## A: basketball shooting (`basketball.py`)
An original 2D projectile simulator with drag and wind. A network chooses launch speed. Training data come from the policy's own shots, relabeled with where each actually landed. Attempt budgets are equal across self-generated arms.
- **H6.** Shots collected adaptively over rounds beat a static set collected all at once.
- **H7.** Failure-driven or difficulty-targeted scenario choice beats random scenario choice.

## B: open-world navigation (`openworld.py`)
Procedural grids with walls, moving agents and sensor noise. Environment sources: a static pool of 60 random maps, a static pool of 60 maps written by a language model, fresh random scenarios, a fixed curriculum, failure-driven and difficulty-targeted sampling, and planner demonstrations.
- **H8.** Fresh random scenarios beat the static random pool.
- **H9.** The language-model pool beats the random pool of the same size.
- **H10.** Failure-driven or difficulty-targeted sampling beats fresh random sampling.

The fixed curriculum was written by the AI author, not a person. No human-designed environments or human data are tested.

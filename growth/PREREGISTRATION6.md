# Preregistration 6: can a model build the scenario generator itself?

Written 2026-12-21, before any generator was requested. Local file only.

## Design
Each of claude-sonnet-5-6 and claude-opus-5-6 gets the same plain-language task five times (independent sessions, one attempt, no repair, effort low) and must return one Python program that prints training scenarios for the open-world navigation task of study 3B. Programs are read before running and run in a macOS sandbox with network and file writes denied. A fixed checker (bounds, reachability, agent placement, noise range) accepts or rejects each scenario.

A program **works first time** if it runs, prints JSON, and at least 95% of 3,000 scenarios pass the checker.

Downstream: for each working program, the study-3B loop (30 seed demonstrations, 10 rounds of 300 attempts) is run with its scenarios, seeds 320-329, against the hand-written random generator on the same seeds. Both tests from study 3B are used.

## Hypotheses
- **K1:** at least 8 of the 10 programs work first time.
- **K2:** averaged over working programs, held-out success is not worse than the hand-written generator by more than 2 points (paired over seeds, 95% t interval, per model).

## Limits stated in advance
- The "conventional" baseline was also written by an AI (in an earlier session); no human engineering time is measured, so no effort saving can be claimed.
- A 2D grid. No graphics, animation, physics engine, video or robot.
- The test scenarios come from the hand-written generator, which favours it.

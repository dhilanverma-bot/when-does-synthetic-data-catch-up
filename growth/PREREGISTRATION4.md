# Preregistration 4: does richer feedback make self-generated data more useful?

Written before `feedback.py` was run. Local file, not registered with a third party.

**Origin, disclosed:** the hypothesis came from looking at studies 2 and 3. In study 3A the made-shots-only arm was already worse than relabeling (seeds 200-209). This study repeats that contrast on new seeds and adds an intermediate feedback level, label noise and budget analysis. F1 is therefore a replication, not a fresh prediction.

## Design
Basketball simulator, network, seed shots (20), 10 rounds of 200 attempts and 8,000 steps per round, exactly as study 3A with random scenarios. Only the feedback differs. Seeds 300-309, paired.

| Arm | What the learner is told after a shot | Training label |
|---|---|---|
| landing_0 | where the ball fell | (landing distance, speed used) |
| landing_0.1, landing_0.3, landing_1 | same with Gaussian noise, sd in metres | (noisy distance, speed used) |
| direction | made, short or long | speed used, or speed +/- 0.5 m/s |
| passfail | made or missed | speed used, made shots only |
| oracle | nothing; a solver gives the answer | exact speed |

The arms keep different numbers of examples; that is part of what feedback level means, and is reported.

## Hypotheses (two-sided paired 95% t intervals, in-range success)
- **F1** (replication): at 2,000 attempts, landing_0 > passfail.
- **F2:** at 2,000 attempts, landing_0 > direction > passfail.
- **F3:** the shortfall from oracle at 400 attempts is larger for passfail than for landing_0.
- **F4:** landing_0.3 (noisy) still beats passfail (noiseless) at 2,000 attempts.

## Secondary, descriptive
Attempts needed to reach 90% in-range success (per seed; "not reached" reported); success on farther and windier shots. No correction for multiple comparisons. Ten seeds, no power analysis.

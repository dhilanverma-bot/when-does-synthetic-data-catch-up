# Novelty audit (checked 2026-12-21)

This supplements `LITERATURE_REVIEW.md`. It makes **no novelty claim**. Where a hypothesis was "not found", that means a short, non-systematic web search did not find it.

**How the sources were read.** Every link below was opened, through a fetch tool that returns a model-written summary. "(abs)" means only the abstract page was read. Some long pages were cut off after about 100,000 characters (Cosmos Policy, UMI, Diffusion Policy, LIBERO, RoboCurate, F4R, DemoFoundry, SUN, virtual try-on, DGAC). Re-check every number against the paper before citing it. "Not read" marks a cell the opened pages did not cover.

## 1. Verdicts on the four hypotheses

| Hypothesis | Already tested? | What exists | What was not found |
|---|---|---|---|
| (a) Value of self-generated data depends on how informative feedback per attempt is | **Yes, in its parts. Expect reviewers to see it as known.** | Relabeling by the achieved outcome works and beats discarding failures ([HER](https://arxiv.org/abs/1707.01495), [GCSL](https://arxiv.org/abs/1912.06088), [LfH](https://arxiv.org/html/2607.09042v1)). [TossingBot](https://arxiv.org/html/1903.11239) labels every throw from where it landed, which is our "landing" arm. Relabeled rollouts add to human corrections ([SeRA](https://arxiv.org/html/2611.24273v1)). Success-filtered rollouts help on one bit per trajectory ([ReGuide](https://arxiv.org/html/2606.28939v1)) or only slightly ([chess study](https://arxiv.org/html/2611.12676)). | One study ordering landing, noisy landing, direction, pass/fail and expert labels at matched attempt budgets. |
| (b) Effect of imperfect verifiers on downstream imitation learning | **Partly. Tested with injected noise for LLM RL; in robotics only by comparing whole verifiers or filters.** | Injected false positives and negatives in LLM RL ([2605.25252](https://arxiv.org/abs/2605.25252), [2604.07666](https://arxiv.org/abs/2604.07666), both abs). Better verifier precision goes with better robot policy ([NeuRobot](https://arxiv.org/html/2612.10197)). Better synthetic-data filters give better policies ([RoboCurate](https://arxiv.org/html/2602.18742), [replay consistency](https://arxiv.org/abs/2612.08489) (abs)). | A robot or imitation study that sets verifier error rates directly and measures the retrained policy. |
| (c) Failure-driven synthetic data selection | **Yes.** | [IntervenGen](https://arxiv.org/html/2405.01472), [F4R](https://arxiv.org/html/2609.35575), [RoboMD](https://arxiv.org/abs/2412.02818) (abs). | Nothing that would support a novelty claim. |
| (d) Economics and break-even of synthetic vs human demonstrations | **Yes, per method and per task.** | [SUN](https://arxiv.org/html/2608.31167), [DemoFoundry](https://arxiv.org/html/2611.34671), [virtual try-on](https://arxiv.org/html/2611.05163). | A break-even that counts extraction yield, rejected clips, fixed seed-data cost and price uncertainty, for generated *egocentric human* video. |

## 2. Matrix: works not fully covered in the literature review

Columns are split into two tables so they stay readable. Rows share names.

### 2a. What was done

| Work | Question | Method | Data | Setup | Baselines |
|---|---|---|---|---|---|
| [Diffusion Policy](https://arxiv.org/html/2303.04137v5) | Can action diffusion be a better visuomotor policy? | Conditional denoising over action sequences, receding horizon | e.g. 200 proficient demos per Robomimic task, 1,000 scripted for block pushing, 162 to 284 for bimanual tasks | 15 tasks, 4 sim benchmarks, plus real tasks | LSTM-GMM, IBC, BET |
| [Dreamitate](https://arxiv.org/html/2406.16862) | Can a generated video be the policy? | Video diffusion fine-tuned on human demos; tool tracked from generated frames | 356 to 727 demos per task | 4 real tasks, 32 to 40 trials each | Diffusion Policy |
| [Cosmos Policy](https://arxiv.org/html/2601.16163) | Can a video world model be adapted into policy, world model and value function? | One post-training stage on Cosmos-Predict2-2B; best-of-N planning | 50 demos per task (LIBERO, RoboCasa), 185 real ALOHA demos, 648 rollouts | LIBERO, 24 RoboCasa tasks, 4 real tasks | Diffusion Policy, π0, π0.5, OpenVLA-OFT, GR00T-N1.5, FLARE and others |
| [LIBERO](https://arxiv.org/html/2306.03310) | How does knowledge transfer in lifelong robot learning? | Procedurally generated tasks; behavior cloning | 130 tasks, 50 teleoperated demos each | 3 policy architectures, 3 seeds | Sequential finetuning, multitask, EWC, ER, PackNet |
| [RoboCasa](https://arxiv.org/html/2406.02523) | Does large simulation with generated trajectories help? | Kitchen simulator, MimicGen expansion | 1,250 human atomic demos; 3,000 generated per task on 24 tasks | 100 tasks; some real transfer | BC-Transformer, Diffusion Policy, Human-50 |
| [UMI](https://arxiv.org/html/2402.10329) | Can handheld grippers replace on-robot teleoperation for collection? | Instrumented gripper, relative-trajectory diffusion policy | 250 to 305 demos per lab task; 1,400 in-the-wild | Real tasks, mostly 20 trials | Ablations; spacemouse teleop for speed only |
| [Open X-Embodiment](https://arxiv.org/html/2310.08864) | Does pooling robots give positive transfer? | RT-1-X, RT-2-X | Over 1M trajectories, 22 embodiments, 60 datasets | Real robots at several labs | Each lab's original method, RT-1, RT-2 |
| [EgoMimic](https://arxiv.org/html/2410.24221) | Does human egocentric data scale imitation better than robot data? | Aria video co-trained with teleoperation | 60 to 100 human minutes, 120 to 300 robot minutes per task | 3 real tasks, 40 to 50 rollouts | ACT, MimicPlay, no-human ablation |
| [Ctrl-World](https://arxiv.org/html/2510.10125) (action-conditioned world model) | Can a world model evaluate and improve a policy? | Pose-conditioned video model; fine-tune π0.5 on imagined successes | DROID, 95k trajectories; 400 imagined per task, 25 to 50 kept | Real DROID tasks | Base π0.5 only |
| [IRASim](https://arxiv.org/abs/2406.14540) (abs) (action-conditioned world model) | Can action-to-video simulate manipulation? | Diffusion transformer with per-frame action conditioning | Not read | Video quality, policy evaluation, Push-T planning | Video baselines |

### 2b. What was found and what it leaves open

| Work | Findings | Limitations | Relation to ours | Remaining opportunity |
|---|---|---|---|---|
| Diffusion Policy | 46.9% average improvement | Needs adequate demos; slower inference | Candidate learner for a video study | Data-source comparison with the learner held fixed |
| Dreamitate | 92.5% vs 55% (rotation), 85% vs 55% (scooping), 92.5% vs 12.5% (sweeping) | Needs trackable tool; heavy occlusion; not real-time | Generation used at test time, not as training data | Whether its outputs could substitute as training data |
| Cosmos Policy | 98.5% LIBERO; 67.1% RoboCasa; 93.6 average real score | About 5 s per planned chunk; planning needs rollouts | Strong backbone, trained on real demos | Effect of replacing those demos with generated ones |
| LIBERO | Sequential finetuning beat lifelong methods on forward transfer; naive pretraining can hurt | Lifelong-learning focus; no human video | Testbed option | Human-video vs generated-video arms (not provided) |
| RoboCasa | Success 28.8% (Human-50) to 47.6% (Generated-3000) | Kitchens; jerky generated motions; navigation excluded | Shows generated *robot* data helps from a human seed | Price per accepted demo; egocentric human video |
| UMI | Cup task 20/20; over 3x spacemouse throughput | No policy-success comparison against teleop; SLAM needs texture | Cheaper human collection is a competing baseline to synthesis | Break-even of UMI vs generation |
| Open X-Embodiment | About 50% higher success on small-data domains; large-data domains could get worse | No rule for when transfer is positive | Real pooled data baseline | Out of scope on this hardware |
| EgoMimic | 88% vs 55% laundry; 2 h robot + 1 h human scored 128 vs ACT's 74 on 3 h robot (methods differ too) | Single-task; small trial counts; needs robot data | Real-human baseline a generated-video study must match | Generated ego video in the same slot, matched hours |
| Ctrl-World | 38.7% to 83.4% on downstream tasks | **Success of imagined trajectories is labeled by humans**; model underestimates success | Direct example of a generate, verify, retrain loop | Replace the human verifier and measure the cost of its errors |
| IRASim | Planning raised Push-T IoU from 0.637 to 0.961 | Not read | World model as generator or evaluator | Not assessed |

## 3. Evidence behind each verdict

### (a) Feedback informativeness

| Source | What it compares | Result | Why it matters here |
|---|---|---|---|
| [HER](https://arxiv.org/abs/1707.01495) (abs), [GCSL](https://arxiv.org/abs/1912.06088) (abs) | Relabel attempts with what they achieved | Enables learning from sparse feedback, without experts | Core idea of the landing arm |
| [Eysenbach et al.](https://arxiv.org/abs/2206.03378) (abs) | Theory of outcome-conditioned imitation | Existing methods need not improve the policy | Do not claim relabeling always helps |
| [TossingBot](https://arxiv.org/html/1903.11239) | Throwing, residual label from measured landing point | Works on a real robot; no success-only residual was compared | Nearest task analog to the basketball study |
| [LfH](https://arxiv.org/html/2607.09042v1) | Hindsight relabeling vs success-reward RL | About 5x fewer training steps; 56% vs 22% on a real task | Relabel vs success-only, tested on robots |
| [SeRA](https://arxiv.org/html/2611.24273v1) | Corrections alone vs corrections plus relabeled rollouts | 80% vs 40% on a real task | Relabel vs corrective feedback |
| [HG-DAgger](https://arxiv.org/abs/1810.02890) (abs), [Sirius](https://arxiv.org/abs/2211.08416) (abs) | Expert corrections on the learner's states | Gains over behavior cloning / baselines | Corrective-feedback line of work |
| [ReGuide](https://arxiv.org/html/2606.28939v1) | Train on guided successful rollouts | 1.3x to 7.7x over small-data base policies | Pass/fail alone can be enough |
| [Chess study](https://arxiv.org/html/2611.12676) | Filtered BC on successful rollouts | About 3 points at two budgets, none at the largest | Pass/fail can add little |
| [Kumar et al.](https://arxiv.org/abs/2204.05618) (abs) | Offline RL vs behavior cloning | Depends on data quality and reward sparsity | The learner also matters, not only the feedback |

**Bottom line.** Preregistration 4 should be described as a **small controlled replication and illustration** of known effects. Possible contribution: the matched-attempt ordering in one open testbed. It is a toy result.

### (b) Imperfect verifiers

- NeuRobot: precision 78.4% to 83.2% went with policy success 74.4% to 78.9%. No errors were injected, and several factors vary across configurations.
- LLM RL with injected noise disagrees on severity: [2605.25252](https://arxiv.org/abs/2605.25252) reports a persistent gap with false negatives hurting faster; [2604.07666](https://arxiv.org/abs/2604.07666) reports about 1 point loss up to 20% noise in its setting.
- [False-success observability study](https://arxiv.org/html/2606.03134): automatic success flags were wrong 47.6% and 31.8% of the time on two simulated tasks. It trains no policy.
- A [verifier survey](https://arxiv.org/abs/2609.09250) (abs) lists trained-policy performance as one way to validate verifiers, so reviewers will treat the question as recognized.
- [SOAR](https://arxiv.org/abs/2407.20635) (abs) improves a real robot with foundation-model evaluation; detector error effects are not in the abstract.

Open, as far as this search found: injected, controlled FP/FN and *systematic* errors in imitation learning. Frame it as "not found", not "first".

### (c) Failure-driven selection

- IntervenGen generates recoveries from mistake states the current policy reaches: 22% to 98%, 6% to 70%, 2% to 80% on three tasks.
- F4R diagnoses real failures and randomizes the failing factors: out-of-distribution average 90.0% vs 71.3% for targeted real-data BC.
- RoboMD searches for failure modes and fine-tunes on them (abs).
- [DGAC](https://arxiv.org/html/2606.21406) builds corrections at failed states. Its opened text has no failure-targeted vs random comparison.

Not novel. A negative or null result from our toy testbed is worth reporting only as such.

### (d) Economics

| Source | Reported figure | Assumption to question |
|---|---|---|
| [SUN](https://arxiv.org/html/2608.31167) | Cost parity at 35 successful demos per task (16 to 57) | Labor at $7.25/h, GPU at $0.51/h; no engineering time |
| [DemoFoundry](https://arxiv.org/html/2611.34671) | $0.855 per demo at 100 demos vs $2.42 teleoperation; my solve of their formula gives parity near 6 demos | $3/GPU-h; renderer training not costed; the cited source for $290/h did not show that number when opened (see `ECONOMICS.md`) |
| [Virtual try-on](https://arxiv.org/html/2611.05163) | Same success at about one third of collection person-hours | Person-hours only, no dollar cost; teleop video still needed per robot |

## 4. What can honestly be said

1. A small, open, controlled testbed that varies feedback type and verifier error, reporting null and negative results.
2. Possibly worth a real study: controlled and systematic verifier errors on a robot benchmark; a yield-adjusted break-even with price ranges.
3. Do not write "first", "novel" or "no prior work". Before submission, search Google Scholar, OpenReview and recent CoRL, RSS, ICRA and NeurIPS workshop lists, and read the key papers directly.

## Update after studies 7-10 (2026-12-21)
Relabeling is prior art. The narrow observation here (model-written environments gaining more from relabeling than random ones,
on new test sets) was not searched for specifically, so no novelty is claimed for it either. Do that search before submission.

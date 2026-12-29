# Literature matrix (checked 2026-12-21)

Entries were read through a summarizing fetch tool: re-check numbers against the source before citing. **[abs]** means abstract only. The search was not systematic.

## Verdict on your idea

- **Your report's "missing experiment" is partly taken.** [Wh0](https://arxiv.org/abs/2606.22136) (June 2026) trains robot policies with *generated* egocentric hand video and compares against real ego video.
- Its comparison is confounded (5,511 real episodes against 50k generated samples, different sampling ratios, real labels' pipeline not described, no significance test).
- **Still open, as far as this search found:** matched counts and hours, one identical extraction pipeline, multiple seeds, extraction yield reported for both.
- Evidence so far supports generated human video *adding to* robot data, not *replacing* real human video.
- **Failure-driven generation already exists:** [F4R](https://arxiv.org/abs/2609.35575) [abs], [recovery supervision](https://arxiv.org/abs/2610.05151) [abs]. Do not claim it as new.

## Matrix

| Work | Data and method | Benchmark, baseline | Headline result | Limitation | Relation |
|---|---|---|---|---|---|
| [Wh0](https://arxiv.org/abs/2606.22136) 2026 | Generated ego video, hand reconstruction, VLA | 18 real tasks; teleop-only, +real ego | 8.3% teleop, 21.4% +real, 38.9% +generated | Unmatched comparison | Closest prior work |
| [EgoMimic](https://arxiv.org/abs/2410.24221) 2024 | Aria human video + teleop co-training | 3 real tasks vs ACT | Laundry 88% vs 55% | Needs robot data | Real-human baseline to match |
| [DreamGen](https://arxiv.org/abs/2505.12705) 2025 [abs] | Generated robot video, pseudo-actions | Humanoid | 22 new behaviors (arXiv) | Robot view, seed teleop | Adjacent |
| [Gen2Act](https://arxiv.org/abs/2409.16283) 2024 [abs] | Generated human video conditions a policy | Real manipulation | Generalizes to new motions | Still needs robot data | Adjacent |
| [Dreamitate](https://proceedings.mlr.press/v270/liang25b.html) 2025 | Video model tuned on human demos | 4 real tasks | Executes generated video | Needs task demos | Adjacent |
| [TASTE-Rob](https://arxiv.org/abs/2503.11423) 2025 | Generated ego hand-object video | MuJoCo, 50 tasks | 96% vs 84% with pose refinement | No real-video control | Partial |
| [EgoEngine](https://arxiv.org/abs/2606.12604) 2026 [abs] | Real ego video to robot demos | Dexterous tasks | Zero-shot, no robot demos | Input is real footage | Conversion step |
| [MimicGen](https://proceedings.mlr.press/v229/mandlekar23a.html) 2023 | Adapts ~200 demos to 50,000+ | 18 tasks | Strong imitation results | Starts from human data | Automatic expansion |
| [Cosmos](https://arxiv.org/abs/2501.03575) 2025 | Open video world models | Video metrics | Tokenizer gains | No policy substitution result | Generator |
| [Cosmos Policy](https://arxiv.org/abs/2601.16163) 2026 | Video model adapted to actions | LIBERO, RoboCasa | 98.5%, 67.1% | Uses robot demos | Policy backbone |
| [LIBERO](https://arxiv.org/abs/2306.03310) 2023 | 130 sim tasks, 50 demos each | Lifelong learning | Benchmark | No human video | Candidate testbed |
| [RoboCasa](https://arxiv.org/abs/2406.02523) 2024 | Kitchen sim + MimicGen | 100 tasks | 28.8% human vs 47.6% generated | Robot trajectories, kitchens | Sim augmentation |
| [Open X-Embodiment](https://arxiv.org/abs/2310.08864) 2023 | Pooled real robot data | 22 embodiments | About 50% gain in small-data domains | Robot data only | Real baseline |
| [UMI](https://arxiv.org/abs/2402.10329) 2024 | Handheld grippers | Real tasks | Cup task 20/20 | Real collection | Cost baseline to beat |
| [Diffusion Policy](https://arxiv.org/abs/2303.04137) 2023 | Action diffusion | Robomimic and others | 46.9% average gain | Needs demos | Policy backbone |
| [Domain randomization](https://arxiv.org/abs/1703.06907) 2017 | Randomized renders | Real grasping | About 1.5 cm localization | Narrow task | Synthetic-to-real |

## Imperfect verifiers

No study found that injects controlled false-accept and false-reject rates and measures the retrained robot policy. Closest: [NeuRobot](https://arxiv.org/abs/2612.10197) (better verification precision, better policy), [CriticHack](https://arxiv.org/abs/2610.02527), [coverage shift in VLM monitoring](https://arxiv.org/abs/2610.24801), and a [survey of robot verifiers](https://arxiv.org/abs/2609.09250). Absence in a limited search is not proof of novelty.

## Compute a real study needs

- Cosmos-Predict2.5-2B video generation: [32.54 GB VRAM](https://huggingface.co/nvidia/Cosmos-Predict2.5-2B), about 229 s per clip on an H100.
- Policy finetuning (openpi figures, not LIBERO-specific): [over 22.5 GB LoRA, over 70 GB full](https://github.com/Physical-Intelligence/openpi).
- Linux with NVIDIA. This Mac is not enough.

## Background and history cited in the paper

| Work | What it shows (as checked) |
|---|---|
| [STaR](https://arxiv.org/abs/2203.14465) | Fine-tunes on its own rationales that reach correct answers |
| [ReST](https://arxiv.org/abs/2308.08998) | Improves a policy on samples from itself with offline RL |
| [Shumailov et al.](https://www.nature.com/articles/s41586-024-07566-y) | Recursive training on generated data loses distribution tails |
| [Zhang and Shah](https://arxiv.org/abs/2606.18247) [abs] | Fine-tunes on rollouts passed by a visual verifier |
| [LoopEngine](https://arxiv.org/abs/2612.06147) [abs] | Post-trains on rollouts using binary task outcomes |
| [Kinect](https://people.cs.pitt.edu/~chang/231/y17/PoseRecognition.pdf) | Synthetic depth training, real test frames; poses from motion capture |
| [FlowNet](https://openaccess.thecvf.com/content_iccv_2015/html/Dosovitskiy_FlowNet_Learning_Optical_ICCV_2015_paper.html) | 22,872 synthetic pairs; transfers to benchmarks |
| [AlphaZero](https://arxiv.org/abs/1712.01815) | Self-play from rules |
| [Rubik's Cube hand](https://arxiv.org/abs/1910.07113) | Simulation-trained; 20% full solves of hard scrambles with a sensor cube |
| [Fake It Till You Make It](https://arxiv.org/abs/2109.15102) | Synthetic images near real on parsing, better on landmarks |

## Games, virtual worlds and world models (checked 2026-12-21)

**Corrections to the brief.** "Playing for Data" is a **2016** ECCV paper using **GTA V**, not a 2026 GTA VI study. GTA VI was released on [November 19, 2026](https://www.rockstargames.com/newswire/article/39akk424a9oo53/grand-theft-auto-vi-now-available).

**Terms of use.** [Take-Two's](https://www.take2games.com/legal/en-US/) and [Rockstar's](https://www.rockstargames.com/legal) terms (updated Feb 28, 2025, section 2.3) prohibit using their services or content "to develop, train, enhance, or provide source material for ... any Generative AI Tools", and license them for personal, non-commercial use. Whether the AI clause reaches a control model is unclear; this is not legal advice. NBA 2K-specific and platform terms were not read. No game data was collected for this project.

| Work | Finding (as checked) | Limit |
|---|---|---|
| [Playing for Data](https://arxiv.org/abs/1608.02192) 2016 | 24,966 GTA V frames labelled in 49 hours; adding them raised CamVid mIoU 3.9 points | Segmentation only; research/educational use |
| [Dactyl](https://arxiv.org/abs/1808.00177) 2018 | Randomized simulation transferred to a real hand: 43.4 sim vs 18.8 real consecutive successes (state input) | Reality gap; 10 real trials |
| [AI2-THOR](https://arxiv.org/abs/1712.05474) 2017 | Interactive indoor environments | Platform paper; sim-to-real open |
| [RoboCasa365](https://arxiv.org/abs/2603.04356) ICLR 2026 | Real-only 61.8% vs sim-and-real 79.8% real success; MimicGen data hurt at 10% target data (40.0 to 35.9), helped at 100% | Kitchens only |
| [Isaac Lab](https://arxiv.org/abs/2511.04831) 2025 [abs] | GPU-parallel physics, rendering, randomization, learning | No performance figures read |
| [FailureGen](https://arxiv.org/abs/2611.22367) 2026 | World-model failure data: detector AP 0.41 to 0.51 | Preliminary; detection only |
| [CureWM](https://arxiv.org/abs/2610.09134) 2026 | World models often predict success for failing actions; success-like predictions on LIBERO failures 80% to 30-43% after repair | Does not show better control |
| [Genie 3](https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/), [Genie 4](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/introducing-genie-4/) | Real-time interactive generated worlds | No robot-learning results |
| [PAIRED](https://arxiv.org/abs/2012.02096), [Prioritized Level Replay](https://arxiv.org/abs/2010.03934) [abs] | Adaptive environment choice improves transfer or test return | Game and grid benchmarks |
| [Procgen](https://arxiv.org/abs/1912.01588) [abs] | Procedural diversity and generalization | Games |
| [Holodeck](https://arxiv.org/abs/2312.09067) [abs] | Language model builds 3D embodied environments | Simulation only |
| [Eureka](https://arxiv.org/abs/2310.12931) [abs] | Language model writes rewards | Generates rewards, not worlds |

**Novelty verdict.** Adaptive environment generation (PAIRED, PLR), language-generated worlds (Holodeck), game imagery as data (Playing for Data) and world-model failure data (FailureGen) all exist. Combining them is not by itself a contribution. What this project adds is a small controlled comparison in open code, including null and negative results.

## Relabeling and frontier announcements (added 2026-12-21)

- Hindsight Experience Replay (arXiv 1707.01495) and GCSL (arXiv 1912.06088): relabel attempts with the achieved outcome. Abstract pages read.
- Anthropic, Claude Opus 5.6 / Sonnet 5.6 announcement and changelog (2026-12-21): reported 3D, spatial and simulation gains; Claude 3D Builds beta; a company-run robotics simulation score without a described training method.
- OpenAI, "The next generation of game development" (2026-12-21): GPT-Ada via OpenAI Voyager, restricted; editable 3D game worlds; no robotics or synthetic-data claim and no quality benchmark.
- See NOVELTY_AUDIT.md for the other added works.

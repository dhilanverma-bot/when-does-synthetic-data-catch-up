# Phase 2 sources (checked 2026-12-21)

**Read depth.** FULL = I read the paper text directly (only Richter). SUM = page opened with a fetch tool that returns a model-written summary, not raw text. PART = SUM covering only the first 100k characters. ABS = abstract only. UNVERIFIED = not opened or blocked; do not cite. **Check every SUM/PART/ABS number against the original before it goes in the paper.**

## 1. Historical transitions

**(a) Flight simulation.** `ntrs.nasa.gov/citations/19940007058` is **not** Hays et al. It is M. M. Cohen, "Transfer of training for aerospace operations" (1993, SOAR '92 proceedings) [SUM]. Hays, Jacobs, Prince & Salas, *Military Psychology* 4(2):63–74, https://doi.org/10.1207/S15327876MP0402_1: **UNVERIFIED** (publisher returned 403). A related 1990 report, https://apps.dtic.mil/sti/tr/pdf/ADA228733.pdf, also returned 403. Search snippets describe its findings, but do not cite them until someone reads it (library access). de Winter et al. 2012 motion meta-analysis (https://trid.trb.org/view/1139530): UNVERIFIED (connection refused).

**(b) Racing/driving.** Robot racing: Swift (Kaufmann et al., *Nature* 2023, https://pmc.ncbi.nlm.nih.gov/articles/PMC10468397/) [SUM]. Trained by RL in simulation, then fine-tuned with residual models fitted on about 50 s of real flight. It won 5/9, 4/7 and 6/9 races against three human champions. *Counter:* a single track, sensitive to appearance changes such as lighting, no crash recovery. So this is simulation plus real data, not simulation alone. **Human** sim-racing to real-track lap-time transfer: **UNVERIFIED**. I found no readable controlled study (one candidate, https://pubs.lib.uiowa.edu/driving/article/id/28641/, was blocked).

**(c) Autonomous driving.** Osiński et al. 2019, https://arxiv.org/html/1911.12905 [SUM]: CARLA-trained RL policy driven on a full-size car in 9 scenarios, 400+ test drives, about 2.5 km. *Counter:* above a basic competence level, simulation scores correlated poorly with real ones; real results were noisy; interventions were needed. Gigaflow self-play (https://arxiv.org/abs/2502.03349) [ABS] reports 17.5 years of driving between incidents, but in simulation and on recorded scenarios, not on vehicles.

**(d) Playing for Data.** Richter et al. 2016, https://arxiv.org/pdf/1608.02192 [FULL]. 24,966 GTA V frames labeled in 49 h (7 s/image vs 60 min for CamVid). CamVid mean IoU: real only 65.0; synthetic only **43.6**; 25% real + synthetic 63.9; 33% + synthetic 65.2; 100% + synthetic 68.9. KITTI: 59.0 to 61.6. *Counter:* synthetic alone was far worse than real, and the recipe ended with fine-tuning on real data.

**(e) Domain randomization.** Tobin et al. 2017, https://ar5iv.labs.arxiv.org/html/1703.06907 [SUM]. Object localization to about 1.5 cm on real images with simulation-only training; 38/40 real grasps. *Counter/scope:* simple geometric objects, fixed table height; removing distractors raised error to about 7.2 cm in cluttered tests.

**(f) Dactyl.** OpenAI 2018, https://ar5iv.labs.arxiv.org/html/1808.00177 [SUM]. About 100 years of simulated experience with randomization. Block rotation, mean consecutive successes: sim 43.4, real 18.8; real with no randomization 1.1. *Counter:* real performance was below sim in every reported task; one seed per ablation. This is RL, not imitation from demonstrations.

**(g) MimicGen.** Mandlekar et al. 2023, https://arxiv.org/html/2310.17596 [PART]. About 200 human demos expanded to over 50K across 18 tasks. Square: 11.3% (10 source demos) to 90.7% (1,000 generated). 200 generated demos performed comparably to 200 human demos in most cases; diminishing returns from 1,000 to 5,000. *Counter:* real robot only 36% (Stack) and 14% (Coffee); needs subtask structure and object poses; success filtering can bias data. It multiplies human data rather than replacing it.

**(h) DreamGen.** NVIDIA 2025, https://arxiv.org/html/2505.12705 [SUM]. Video world model plus inverse-dynamics pseudo-actions. With 10–13 real trajectories per task, success rose 37% to 46.4% (GR1), 23% to 37% (Franka). New environments: 0% to 28.5%. *Counter:* world model was fine-tuned on teleoperation (2,884 GR1 trajectories); 240k RoboCasa samples took 54 h on 1,500 L40 GPUs. TwinTrial (https://arxiv.org/abs/2612.26425) [ABS]: a world model can rank policies correctly yet get 46% of trial verdicts wrong (this concerns evaluation, not training data).

## 2. Model developments, 2025–2026

| Developer / item | Date; availability | Demonstrated | Evidence that it *trains* robots |
|---|---|---|---|
| Anthropic **Project Fetch phase two**, Claude Opus 4.7 [SUM] https://www.anthropic.com/research/project-fetch-phase-two | 2026-06-18; research report | Wrote robot-dog control code at least 10x faster than prior human teams; failed at closed-loop ball nudging | None; no policy trained |
| Anthropic **Project Pilot** [SUM] https://www.anthropic.com/research/project-pilot | 2026-07-24 | Drone person-following; Fable 5 best; cannot navigate between rooms | None described |
| Anthropic **Claude Fable 5.2** (Mythos 5.2 restricted) [SUM] https://www.anthropic.com/claude-fable-and-mythos-5-2 | 2026-11-09; Fable generally available | Robot-control video; RoboDojo Sim 64.9% (vendor-run, simulation) | None described |
| Anthropic **Claude Opus 5.6 / Sonnet 5.6** [SUM] https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6 | 2026-12-21; generally available | RoboDojo Sim 82.2% / 59.6% (vendor-run, simulation) | None described |
| Anthropic **Model Hardware Standard** [SUM] https://www.anthropic.com/news/model-hardware-standard-arm | article 2026-12-16; research preview | Agents operating and programming devices | None |
| OpenAI **Robotics** effort [SUM] https://techcrunch.com/2026/07/21/the-anthropic-physical-intelligence-rumor-roiling-ai-twitter/ | announced late May 2026 (press) | Hiring announcement | None |
| OpenAI **GPT-Ada** via **Voyager** [SUM] https://openai.com/index/voyager/ | page undated; GPT-Ada in API/Codex, robotics access for selected partners | Controls a simulated and a real robot; learned a piano piece with coaching | No numbers published; no training-data study |
| DeepMind **Genie 4** (world model) [SUM] https://deepmind.google/blog/genie-4-a-new-generation-of-world-simulation/ | 2026-10-27; trusted testers | Interactive worlds; robot demo videos | None quantitative; drift and physics limits stated |
| DeepMind **Veo world simulator** [SUM] https://arxiv.org/html/2512.10675v1 | 2025-12; research | Ranks 8 policy checkpoints, 1600+ real trials; underestimates absolute success | **Evaluation only**; policies trained on teleoperation |
| DeepMind **Gemini Robotics 1.5** [ABS] https://arxiv.org/abs/2510.03342 | 2025-10 | Cross-embodiment VLA with "motion transfer" | Abstract says it learns from varied robot data; nothing on synthetic |
| DeepMind **Gemini Robotics 2 / ER 2 / On-Device 2** [SUM] https://deepmind.google/blog/gemini-robotics-2-brings-whole-body-intelligence-to-robots/ | 2026-07-30; ER 2 in AI Studio, VLAs early access | Humanoid and bi-arm success rates | Page says nothing about synthetic data |
| NVIDIA **Cosmos 3** (Super, Nano; Edge later) [SUM] https://nvidianews.nvidia.com/news/nvidia-launches-cosmos-3-the-open-frontier-foundation-model-for-physical-ai | 2026-05-31; open downloads | World generation, action reasoning; leaderboard claims | Release gives no training-benefit numbers |
| NVIDIA **GR00T 2** (world action model) [SUM] https://blogs.nvidia.com/blog/robotics-simulation-advancements-corl/ | 2026-11-09; no release date in post | 71% over 50 tasks with 1 demo each, 95% with 5 (vendor) | Trained partly on 100k h **human** egocentric video |

Isaac Lab 3.0 is in the same NVIDIA post (up to 2.5x throughput). DreamZero (arXiv 2602.15922) and DreamDojo (2602.06949): UNVERIFIED, not opened.

## 3. Novelty: human demos vs LLM/code-generated demos

**Bottom line:** I found no paper that does a controlled, same-architecture, ratio-swept comparison of robomimic **human** demos against **LLM-written scripted-controller** demos. That is "not found", not proof it does not exist. The broader claim "agent/code data can match or beat human data" is **already taken**.

Closest, most threatening first:

1. **Agentic Data Curation**, 2026-12-03, https://arxiv.org/html/2612.06252v2 [PART]. Coding agents write demo generators and refine them. Square (BC-RNN, 200 demos): benchmark data 69.0%, first code data 0.0%, curated code data 100%. LIBERO-Long (SmolVLA): 71.4% vs 93.6%, with 8x demos and 4x training steps. LIBERO demos are human SpaceMouse teleoperation (https://arxiv.org/html/2306.03310 [PART]). The paper does not name its Square baseline data, and reports no human/synthetic mixtures. Code uses privileged simulator state.
2. **Revisiting Push-T**, https://arxiv.org/abs/2608.18227 [ABS]. Claude Code (Fable 5) controller: 100% success, 46% fewer steps than the best diffusion policy on 200 human demos. Compares controller with policy, not two training sets.
3. **Manipulate-Anything**, https://arxiv.org/html/2406.18915 [SUM]. Behavior cloning on VLM-generated data is similar to RLBench demos (difference 0.27%, p=0.973) and beats Code-as-Policies data on 10/12 tasks. RLBench demos are scripted, **not** teleoperated.
4. **GenSim2**, https://arxiv.org/html/2410.03645 [PART]. LLM-solver sim data. Real robot, 8 tasks: 10 real demos 0.363; 100 sim demos 0.425; both 0.575. Data counts differ, so demo quality is not isolated.
5. **Scaling Up and Distilling Down**, https://arxiv.org/html/2307.14535 [PART]. LLM-planned data collector 33.8%; distilled policy 67.0%. No human-demo arm.
6. **MimicGen** (1g): generated vs equal-count human demos, but by trajectory transformation, not LLM code.
7. **Sim-and-real co-training**, https://arxiv.org/html/2503.24361 [PART]: MimicGen sim + real; six-task average 45.3% real only, 83.2% mixed; 99% sim best on one task, 99.5–99.9% much worse.
8. **Planar-pushing co-training**, https://arxiv.org/html/2503.22634 [SUM]: planner sim data + human real data; sweeps α in {0, natural, .25, .5, .75, 1}; with 10 real demos 2/20 to 14/20; notes planner/human action gap. Closest **ratio-sweep design**, but the domains differ (sim vs real).
9. **robomimic**, https://arxiv.org/html/2108.03298 [PART]: proficient-human vs multi-human vs machine-generated (RL checkpoints, not scripts). BC-RNN on Can: 100 / 100 / 68.7. Data source strongly affects which algorithm wins.
10. Related, abstract only: **PCAT** (LLM teacher demos; π0.5 12.7% to 29.7%, https://arxiv.org/abs/2612.21809), **Code as DAgger** (agent recovery code; 25.7% to 59.3%, https://arxiv.org/abs/2612.10332), **ARSTAG** (agent-generated sim demos; 74.6% real, https://arxiv.org/abs/2609.24563).

**Defensible angle (my inference):** fix the policy, demo count, scenes and observations; sweep human:LLM-script ratios on Can/Square; give the LLM controller no iterative curation (or report curation as a separate factor); report diversity/multimodality, engineering hours and tokens. Cite items 1, 2 and 8 explicitly, and re-search arXiv before submitting.

## 4. Venues

**ICLR 2027** (San Francisco per workshop pages). Main Apr 26–28, workshops Apr 29–30 (https://iclr.cc/Conferences/2027/Dates). Suggested workshop paper deadline **2027-02-01**; organizer decisions were due 2026-12-07 (https://iclr.cc/Conferences/2027/CallForWorkshops). The official workshop list showed 0 events (https://iclr.cc/virtual/2027/events/workshop). Workshop sites [SUM]:
- **SpaVLE** (embodied AI, world models, manipulation), https://spavle-iclr-2027.github.io/: submit **2027-01-25**, notify Feb 26; up to 9 pages (short 4, tiny 2); double-blind; AI use disclosed, "Purely AI-generated papers are not accepted".
- **Agentic Physical AI**, https://agentic-physical-ai.github.io/: submit 2027-02-01; 8 pages (short 2–4); double-blind; disclose AI; short papers primarily human-written. Page does not confirm ICLR acceptance.
- **SEA (world models)**: UNVERIFIED (2027 page returned 404).
- **AI policy:** mandatory AI-use section (outside page limit) plus form answers. Disclosure is required for, among others, generating synthetic datasets, implementing methods, proposing hypotheses and interpreting results; drafting and code editing are "recommended". Authors are liable for LLM-made falsehoods (https://iclr.cc/Conferences/2027/AIPolicyForAuthors). Workshops may set their own rules.

**ICML 2027.** Main Aug 2–4, workshops Aug 5–6 (https://icml.cc/Conferences/2027/Dates). Workshop call **not yet posted**. Main track: abstract Jan 14, paper Jan 22, 2027; 8 pages; double-blind; mandatory AI Disclosure Statement; $20 submission fee (waiver exists), so **conflicts with a $0 budget** unless waived (https://icml.cc/Conferences/2027/CallForPapers).

**NeurIPS 2027.** Only "Europe" is announced (https://neurips.cc/Conferences/FutureMeetings). Dates, workshops and rules **not announced**. 2026 reference: 9 content pages, double-blind, describe LLM use when it is an important or non-standard part of the method (https://neurips.cc/Conferences/2026/MainTrackHandbook).
**Newest style zip found (2026):** https://media.neurips.cc/Conferences/NeurIPS2026/Formatting_Instructions_For_NeurIPS_2026.zip (link read on the 2026 Call for Papers; zip not downloaded).

**CoRL 2027.** Paris, dates "tba" (https://www.robot-learning.org/). 2027 CFP and rules **not announced**. 2026 reference (https://www.corl.org/contributions/instruction-for-authors): 8 pages including a required Limitations section; double-blind; generative-AI use disclosed; nonexistent references mean desk rejection.

**ICRA 2027** (May 2027, Seoul; city not confirmed from a page I opened). Paper deadline passed (Sep 16, 2026). Workshop acceptances due Jan 31, 2027, so workshop paper calls are **not yet known**; workshop days May 24 or 28 (https://2027.ieee-icra.org/contribute/). Main-paper rules: 8 pages **including references**; double-anonymous; AI-generated text, figures or code disclosed in acknowledgments (https://2027.ieee-icra.org/?p=1964).

**IROS 2027.** Sep 27 – Oct 1, Florence (https://2027.ieee-iros.org/). Deadlines, page limit and AI policy **not posted**. Third-party listings of a March deadline are UNVERIFIED.

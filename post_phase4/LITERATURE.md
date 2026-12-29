# Post-Phase 4 literature and novelty check (searched 2026-12-23)

Extends `phase4/NOVELTY_MATRIX.md` and `phase4/VERIFIED_REFERENCES.md`; their entries are not repeated.

**Read depth.** Pages were opened with a tool that returns a model-written extraction, not raw text, so **nothing was read in full**. *A* = arXiv abstract page. *S* = sections of the HTML paper. Check numbers against the originals before quoting them. "Preprint" means no venue appeared on the page I opened. "PR" means the page stated a peer-reviewed venue. "Not found" means not found in a limited web search, not proof of absence.

## Bottom line

| Candidate | Verdict | Confidence |
|---|---|---|
| (1) Verification quality vs data quantity | **Partly done**, and the robustness-verifier part is very close to taken. The exact three-verifier × three-size grid was not found. | Moderate-high on "partly done"; low that the grid stays open |
| (2) Failure-mode coverage and scaling | **Partly done.** Each ingredient exists. The controlled generator × perturbation-class comparison was not found. | Moderate on "partly done"; low-moderate that the factorial is open |

**Recommendation:** put neither in the current paper. If one follow-up is chosen, take a narrow form of (1), described below, and call it a replication-and-extension.

## INTACT-Zero

**Page:** https://roboparty.github.io/INTACT-Zero/ (RoboParty Lab). Repository: https://github.com/Roboparty/INTACT-Zero (Apache-2.0, one commit; the file list shows website assets, a README and a license). Read: page extraction, repo page, README header only.

- **Claim:** an ~18M-parameter policy, trained only in simulation on 500–1,000 trajectories per task, runs on real robots with no real fine-tuning, at about 5 ms inference on an RTX 5060.
- **Evidence:** videos of four real tasks (letter-block arrangement, Rubik's cube face turn, marker insertion, AirPods case insertion), some uncut for up to about 20 minutes, plus one policy doing three tasks in one take, and perturbation and retry clips.
- **Missing from what I read:** authors, date, paper link, success rates, trial counts, baselines, simulator results, data-generation method, stated limitations. No peer review. No training code or weights seen.
- **Judgement:** a demonstration, not evidence that can be cited for any quantitative claim. Video length is not a success rate.

**Related paper** (link inferred from the shared name and lab; the project page does not link it): *INTACT: Isomorphic Intent-to-Action Learning for Search-Free World Models*, Junhan Sun, Qizhao Geng, Jiawei Du et al. (20 authors), v1 2026-07-28, v2 2026-12-03, preprint, S. https://arxiv.org/abs/2607.26056
- A latent-space world model (JEPA) that maps a visual goal directly to actions, learned from successful, reward-free, action-labelled trajectories.
- Simulation: 95.61 ± 0.59% macro success on four visual control tasks, 3 training seeds × 3 evaluation seeds × 100 episodes. Baseline numbers come from their own protocols.
- Real robot: one task (ClickBell, AgileX Piper), 16,000 simulated episodes, 24/40 (11/20 silver bell, 13/20 blue). The LeWM baseline is "near zero" with no count. The generator of the episodes is not described in what I read.
- Stated limits: known domain indices, task-specific modules, no recovery data, model error propagation.
- The RoboParty code fork (https://github.com/Roboparty/INTACT-JEPA) says code release is in progress and weights are planned.

**Relation to our study:** shares only the theme of simulation-generated data. It has no human-vs-generated arm, no training-budget axis and no data-quality analysis. It uses images and real hardware; we use state and simulation. Its 16,000 episodes and the Zero page's 500–1,000 trajectories are different setups; do not merge them.

## Closest prior work to (1): filtering and verification

**Nearest hit.** *Successful, but Lucky: Policy-Free Physical Health Checks and Repair for Robot Demonstrations*. Jie Zhang. 2026-12-22 (one day old). Preprint. S. https://arxiv.org/abs/2612.36489
- Replays each demonstration under randomized mass and friction and sorts it as robust, uncertain or flagged. **robosuite Square** and Threading, **state-based BC-RNN**, human and MimicGen data.
- At a fixed 531 Square demos: random 50.4%, nominal replay check 51.7%, robustness filter 58.0%, audit-guided repair 67.6% (perturbed-physics success). Full in-place repair on Square–IIWA (1,000-demo setting): 58.0% to 80.3%, 5 seeds.
- Leaves open (from my reading): no dataset-size sweep, no orientation or contact verifiers, no LLM-written-controller data, no Can, only mass and friction, simulation only, repair beyond Square descriptive.

| Work (authors, date, status, read) | Established | Leaves open for us |
|---|---|---|
| [Demo-SCORE](https://arxiv.org/abs/2503.03707): *Curating Demonstrations using Online Experience*. Chen, Lessing, Liu, Finn. 2025-03, v2 07. Preprint per arXiv page (a search listing shows RSS 2025). A | A classifier trained on the policy's own rollouts filters demos; abstract reports 15–35% higher success | Needs rollouts; no physics verifier; no size grid seen |
| [DemInf](https://arxiv.org/abs/2502.08623): *Robot Data Curation with Mutual Information Estimators*. Hejna, Mirchandani, Balakrishna et al. 2025-02. PR, RSS 2025. A | Mutual-information scores; 5–10% gain on RoboMimic | Human-quality ranking, not success or robustness verification |
| [TUCO](https://arxiv.org/abs/2610.05407). Zhu, Zhao, Tang et al. 2026-10. Preprint. A | Influence-based curation of **simulation** demos, on RoboMimic and OmniReset | Aimed at co-training and transfer; uses target rollouts |
| [Validity Matters](https://arxiv.org/abs/2612.01738). Wang, Yu, Chen et al. 2026-12. Preprint. A | Scores whether a sim demo still succeeds when replayed in a target domain; selects a fixed-size subset balancing coverage and validity | Needs a few target labels; no verifier ladder |
| [Replay-consistency curation](https://arxiv.org/abs/2612.08489). Lee, Lee, Yang. 2026-12. Preprint. A | Dynamics-consistency filtering of synthetic (video-model) data improves policies | Different generator |
| [Targeted Trajectory Repair](https://arxiv.org/abs/2612.32777). Sui, Chen, Li et al. 2026-12-20. PR, AAAI 2027. A | Failure-aware repair data beats matched-count augmentation; ManiSkill3, robosuite, one real arm | Repair, not verifier comparison |
| [Relative Value of Demonstration Data](https://arxiv.org/abs/2611.11947). Guo, Ren, Sun et al. 2026-11. Preprint. A | robomimic Square: the value of one data source against another depends on the **evaluation time limit** (on Can most of the gap persists at longer limits, per the abstract) | Human operators only |
| [SkillMimicGen](https://arxiv.org/abs/2410.18907). Garrett, Mandlekar, Wen, Fox. 2024-10. PR, CoRL 2024. A | 24k generated demos from 60 human demos | No verifier comparison in the abstract |

[MimicGen](https://arxiv.org/html/2310.17596) (matrix row 4; PR, CoRL 2023, S) keeps only generated demos that pass the task-success check. So "keep only task successes" is the baseline, not a contribution.

**What a $0, state-based study could still add.** Few, if any, new ideas, but a specific missing measurement:
- LLM-written-controller data on Can and Square, filtered by task success vs robustness replay, **at equal accepted count**, with a **random subset matched to each filter** and reporting of the acceptance rate and generation cost.
- An orientation/contact verifier only if it is defined before looking at policy results and actually rejects a meaningful share of successes. Pilot that first.
- Test whether filtering helps or only narrows state coverage.

Cautions:
- 5,000 trajectories with ~100 replays each, as in Lucky, is about 500,000 replay rollouts. Start at 200 and 1,000.
- Robustness measured with the same perturbations used for filtering is circular. Hold out a perturbation family and use fresh seeds.
- "Physics-aware" in one simulator is not evidence of real-world quality.
- Verifiers can be gamed by the LLM controller if it can see them; proxy checks can diverge from the goal ([Skalse, Howe, Krasheninnikov, Krueger, *Defining and Characterizing Reward Hacking*](https://arxiv.org/abs/2209.13085), 2022, preprint per page, A).

## Closest prior work to (2): failure modes, coverage, feedback

| Work | Established | Leaves open |
|---|---|---|
| [THE COLOSSEUM](https://arxiv.org/abs/2402.08191). Pumacay, Singh, Duan et al. 2024-02. PR, RSS 2024. A | 14 perturbation types; 30–50% drop for single ones, at least 75% combined | Evaluation only; does not compare data generators |
| [Compositional data collection](https://arxiv.org/abs/2403.05110). Gao, Xie, Xiao, Finn, Sadigh. 2024-03. PR, RSS 2024. A | Visual policies can compose factors; collection strategy changes unseen-combination success | Human data; no LLM or feedback generator |
| [Decomposing the Generalization Gap](https://arxiv.org/abs/2307.03659). Xie, Lee, Xiao, Finn. 2023-07. Preprint per page. A | Ranks factors by generalization difficulty | Vision; no generation loop |
| [PCAT](https://arxiv.org/abs/2612.21809). Sun, Zhang, Guo et al. 2026-12-14. Preprint. A | LLM teacher adapts demos to student failures over rounds; π0.5 from 12.7% to 29.7% on three domain-randomized RoboTwin tasks | No held-out or compositional split in the abstract |
| [IntervenGen](https://arxiv.org/abs/2405.01472). Hoque, Mandlekar, Garrett, Goldberg, Fox. 2024-05. Preprint per page. A | Generates corrective data around policy mistakes; large robustness gains | Needs human interventions |
| [Targeted Trajectory Repair](https://arxiv.org/abs/2612.32777) (above) | Feedback-targeted data beats untargeted at matched count | No LLM-proposed perturbations |
| [RoboMD](https://arxiv.org/abs/2412.02818). Sagar, Duan, Vasudevan et al. 2024-12, v4 2026-05. Preprint. A | Learns to find a policy's vulnerabilities; fine-tuning on them helps | Discovery, not a four-generator comparison |
| [Embodied Red Teaming](https://arxiv.org/abs/2411.18676). Karnik, Hong, Abhangi et al. 2024-11. Preprint. A | Model-generated hard **instructions** expose failures | Evaluation; language only |
| [Automatic domain randomization](https://arxiv.org/abs/1910.07113). OpenAI, Akkaya et al. 2019-10. Preprint per page. A | Feedback-driven widening of randomization; real transfer | RL, not BC from demos |
| [Eurekaverse](https://arxiv.org/abs/2411.01775). Liang, Wang, Wang et al. 2024-11. PR, CoRL 2024. A | LLM-generated environment curriculum beats human-designed courses | RL locomotion |
| [CFNBC](https://arxiv.org/abs/2607.27261). D'urso, Roy, Lawrance, Tidd. 2026-07. Workshop, RSS 2026. A | Selecting repair demos by action drift under nuisances beats random | Visual nuisances |

**Verdict detail.** "Failure-targeted data helps" and "LLM- or feedback-driven generation helps" are taken. What was not found: static vs randomized vs LLM-proposed vs feedback-driven generation at **equal frames and equal simulator queries**, scored on in-distribution, known, held-out and compositional splits, with paired uncertainty.

**What a $0 study could add:** that comparison in a small state-based setting. Limits: only pose and dynamics perturbations (no visual ones); the held-out set must be sealed from the LLM and from the person tuning prompts; "LLM-proposed" with a handful of perturbation knobs may barely differ from randomization. It has many more arms and rounds than (1), so it is the riskier choice.

## Brief coverage of the other topics

| Topic | Source (status, read) | Point for us |
|---|---|---|
| Sim-only training | [Wang, Sivakumar, Shang et al., *Sim-to-Real Transfer of World-Action Models from Synthetic Priors*](https://arxiv.org/abs/2606.31101), 2026-06, CVPR 2026 workshop, A | ~800 synthetic demos per task, no real demos, 35% average real success. Sim-only transfer works but partially |
| Real2sim2real | [Torne et al., RialTo](https://arxiv.org/abs/2403.03949), 2024-03, preprint per page, A | Digital twins plus RL improve real robustness by over 67%; needs real data |
| Domain randomization | [Tobin et al.](https://arxiv.org/abs/1703.06907), 2017-03, submitted to IROS 2017 per page, A | Founding visual-randomization result |
| Procedural generation | [Nasiriany et al., RoboCasa](https://arxiv.org/abs/2406.02523), 2024-06, PR RSS 2024, A | Synthetic data shows a scaling trend in large-scale imitation |
| Automated curricula | ADR and Eurekaverse above | Feedback-driven difficulty is established |
| LLM reward / DR design | [Ma et al., Eureka](https://arxiv.org/abs/2310.12931), ICLR 2024, A; [DrEureka](https://arxiv.org/abs/2406.01967), RSS 2024, A | LLMs can match or beat expert rewards in simulation, given a supplied simulator and success signal |
| LLM task generation | [Wang, Ling, Yuan et al., GenSim](https://arxiv.org/abs/2310.01361), 2023-10, ICLR 2024, A | LLMs write tasks and expert demos |
| Data scaling laws | [Lin et al.](https://arxiv.org/abs/2410.18647), 2024-10, v4 2026-06, A | Real data: environment and object diversity matters more than count. A 100/1000/5000 count sweep with fixed diversity may saturate |
| Contact fidelity / sim validity | [Li et al., SIMPLER](https://arxiv.org/abs/2405.05941), 2024-05, preprint per page, A | Sim can correlate with real when control and visual gaps are addressed. It does not validate our contact physics |
| Noise injection | [Laskey et al., DART](https://arxiv.org/abs/1703.09327), PR CoRL 2017, A | **Direct prior art for our noise ablation**: noise on the executed action, clean action as label |
| Counterfactual perturbation | [Wang et al., GLiDE](https://arxiv.org/abs/2403.17124), ICLR 2024, A | Perturbed replays give success/failure labels for grounding LLM plans |
| Independent verification; human expertise | Lucky (fresh-seed re-audit, blinded video check); Eureka (optional human feedback) | I did not find, and did not search hard for, a controlled study isolating the value of human expertise in environment design. Treat as unassessed |

## Actions for the current manuscript (not new experiments)

1. **Cite DART and MimicGen's action-noise appendix** for the noise ablation. MimicGen adds Gaussian noise (default σ = 0.05, not on the gripper) and reports that removing it lowers low-dimensional agent performance by up to about 30% (S). The audit had not read that appendix. Present our ablation as a check of a known technique, not a finding.
2. **Read Guo et al. (2611.11947).** If our human and controller demos differ in length, report how the gap depends on the evaluation horizon. This can be done from logged success times if they exist; label it exploratory.
3. If data filtering or "verification" is mentioned as future work, cite Lucky, Demo-SCORE and DemInf, and claim no novelty.

## Before preregistering any extension

- Read Lucky (2612.36489), Targeted Trajectory Repair, TUCO and Validity Matters in full. Three of the four appeared this month.
- Search OpenReview and ICRA/RSS 2027 preprints again; the area is moving weekly.
- A single-author, one-day-old preprint may change. Its numbers are unreviewed.

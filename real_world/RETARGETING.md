# Human hand demonstrations to robosuite Panda trajectories

Written 2026-12-23. A feasibility note, not a preregistration. Nothing was downloaded, trained or run.

**Read depth.** Web pages were read through a fetch tool that returns a model's answer to my question about each page, not the full text. "HTML" means the arXiv full-text page was queried; "abs" means abstract page only. Check every number against the original before it enters a paper. Search snippets are not cited as evidence.

## Verdict

- **Technically possible** as a simulation pipeline: take hand and object poses, form object-relative end-effector targets, track them with OSC in robosuite, record the simulator's own states and actions, and keep successes.
- **Not possible from hand annotations alone.** The policy observes object pose relative to the gripper, so object pose is needed over time. EgoDex lists hand, body and camera data but no object poses.
- **I found no public dataset that matches Square** (nut on peg) with both hand and object poses. My search was short, so this is not proof of absence.
- **First step:** a positive-control gate on existing teleoperation data, before any human data.

## Evidence for learning from human hand data with no robot data

| Work (read) | Setting and input | Reported result | What it adds beyond the human motion |
|---|---|---|---|
| [EgoZero](https://arxiv.org/html/2505.20290) (HTML) | Real Franka; Aria glasses; 3D object points; 100 demos per task | 74/105 over 7 tasks, 15 trials each | Expert-labelled first-frame points, calibration, automatic demo filtering |
| [Point Policy](https://arxiv.org/html/2502.20391) (HTML) | Real FR3; calibrated third-person cameras; 3D points; 190 demos over 8 tasks | 106/120 in-domain (my sum) | One annotated frame per object; closed if thumb-index distance under 7 cm |
| [Phantom](https://arxiv.org/html/2503.00779) (HTML; CoRL 2025 per [abs](https://arxiv.org/abs/2503.00779)) | Real Franka and Kinova; RGB-D; images | Franka, hand inpainting: 0.40 to 0.92, 25 rollouts each | Robot overlay, grasp heuristics |
| [OKAMI](https://arxiv.org/html/2410.11792) (HTML) | Real GR1 humanoid, dexterous hands; also robosuite | Real 71.7% average, 12 trials per task; robosuite 82% and 84% on two tasks, 50 rollouts (ORION 0% and 10%) | Vision models, object-aware warping, inverse kinematics |
| [ORION](https://arxiv.org/abs/2405.20321) (abs) | One human video per task, parallel jaw | 74.4% average; trials not on page | Object-centric plan |
| [SPOT](https://arxiv.org/html/2411.00965) (HTML) | Real Kinova; 8 iPhone videos per task | 10 trials per task; per-task rates not in text | Grasp chosen separately, hand-set thresholds. Its simulation results do not use human video |
| [R2R2R](https://arxiv.org/html/2505.09601) (HTML) | Real YuMi; object scan plus one video; images | 15 trials per policy; comparable to 150 teleop demos on some tasks, equivalence not established | Analytic grasp sampler, inverse kinematics, synthetic augmentation |
| [ZeroMimic](https://zeromimic.github.io/) (project page) | Passive web video | No robot data; rates only in a chart I did not read | Pretrained grasp and motion models |
| [Human2Sim2Robot](https://arxiv.org/abs/2504.12609), [X-Sim](https://arxiv.org/abs/2505.07096) (abs) | RGB-D video, simulation, then real | Relative gains only on abstract pages | RL in simulation: actions are learned, not human |
| [Real2Sem2Real](https://arxiv.org/abs/2610.28880) (abs) | One RGB video; Isaac Sim or MuJoCo generation; real tests | Matches or exceeds teleop-trained policies (no figures) | Feasible-grasp mapping, object substitution |

Related but not zero-robot-data or not hand-to-policy:

- [EgoMimic](https://arxiv.org/html/2410.24221) co-trains with robot teleoperation; real only. Its z-score normalisation and camera-frame alignment remain useful. [Code](https://github.com/SimarKareer/EgoMimic).
- [MimicGen](https://arxiv.org/html/2310.17596) (HTML, both halves) starts from **teleoperation**. With 10 Square source demos, low-dim BC-RNN rose from 18.7% to 98.0% on D0 with 1,000 generated demos.
- [DexMimicGen](https://arxiv.org/html/2410.24185) also starts from teleoperation; it is not evidence about hand video.
- [dex-retargeting](https://github.com/dexsuite/dex-retargeting) (AnyTeleop; MIT) targets robot hands; its page does not mention parallel jaws. A two-finger gripper needs only a midpoint-and-axis mapping.
- [Object-motion retargeting](https://arxiv.org/abs/2610.20351) (abs) audits phone-captured object motion on eight robots: 31.2% of 157 robot-episode pairs passed. No policy was trained.

In what I opened, nothing reports human hand data to state-based policies on robosuite Lift, Can or Square with no robot data.

## Data options

| Source | Has | Limits |
|---|---|---|
| [EgoDex](https://arxiv.org/html/2505.11709) | 829 h, 194 tasks, hand poses; 2.0 TB | No object poses listed; licence not on the pages read |
| [HOT3D](https://facebookresearch.github.io/hot3d/) | Motion-capture hand and 6-DoF object poses, 33 objects | Its own licence (not read); no listed task is Can or Square |
| [DexYCB](https://dex-ycb.github.io/) | Hand and object pose benchmark; 12 GB per subject; CC BY-NC 4.0 | From memory, not on the page: grasp-and-lift clips including a soup can. Verify. Third-person |
| [EgoSteer](https://huggingface.co/datasets/EgoSteer/EgoSteer-Egocentric) | 74-value state and action, camera transforms; includes EgoDex, HoloAssist and others | No object-pose column seen; licence varies by subset |
| Self-recorded clips | Exactly the needed tasks, fiducials on objects and peg | New human data collection; needs the author's approval. Not egocentric "in the wild" |

I did not check Ego4D, Ego-Exo4D or HoloAssist directly.

## Coordinate alignment

Do not copy world coordinates. Express each segment relative to the object it acts on, as [MimicGen](https://arxiv.org/html/2310.17596) does.

- **Reach and grasp** (object frame): `T_eef(t) = T_obj_sim · S · inv(T_obj_human) · T_hand(t) · C`. `C` is one fixed hand-to-gripper offset; `S` picks a symmetry-equivalent object frame (cylinder yaw for Can, four-fold yaw for a square hole).
- **Transport and place** (goal frame, bin or peg): first retarget the **object** trajectory relative to the goal, then `T_eef(t) = T_obj_target(t) · inv(T_obj_eef)`, using the grasp actually achieved in simulation. Otherwise a small grasp offset becomes a missed insertion.
- Align gravity and table height once per recording session. Connect segments by interpolation.
- Scale positions only for free-space motion, never near contact.

**Actions.** The local robosuite 1.5.2 Panda default is `OSC_POSE`, delta input in [-1, 1] mapped to ±0.05 m and ±0.5 rad, base frame. Use the controller settings stored in the robomimic files, which may differ. Compute each action from the current simulated pose to the next target, resample human data from about 30 Hz to 20 Hz, and slow down if actions clip.

**Observations** come from the simulation rollout, never from the human recording. `phase4/BASELINE.md` notes that the published files store a one-step-old object pose; generated data and evaluation must use one convention.

## Grasp and contact

- Position: thumb-index midpoint. Closing axis: thumb to index. Approach axis: a fitted hand plane, as in Phantom. Project to what the Panda can reach.
- Gripper: thresholded pinch distance with hysteresis. Command closure a few steps early, since the simulated fingers take time to close (to be measured).
- Expected failures: power or side grasps with no parallel-jaw equivalent; grasping the nut body instead of its handle; the thick gripper colliding where fingers did not; object rotating in the grip; insertion failing on centimetre-level pose error (EgoZero reports about 1 to 2 cm hand-pose error). Square is the likeliest to fail.

## When is it no longer human data?

Fix these levels before collecting, and report the share of training frames from each origin.

| Level | Added | Honest label |
|---|---|---|
| L0 | Frame transforms, calibration, resampling, fixed gripper threshold | Retargeted human |
| L1 | Global constants (`C`, thresholds, speed) tuned on pilot clips, then frozen | Retargeted human, tuned |
| L2 | Keeping only replays that succeed in simulation | Retargeted human, filtered. Report yield and failure reasons |
| L3 | Interpolated reaches, scripted or sampled grasps, scripted insertion | Hybrid human and programmatic |
| L4 | Per-demo manual edits, teleoperated corrections, residual RL | Not human demonstration data; "human-guided" |

Interpolation between segments is L3 frames even though MimicGen treats it as routine. Do not borrow Phase 4 controller code for human-arm grasps: that would contaminate the comparison.

## Keeping a weak pipeline from reading as weak human data

**Positive-control ladder** on the existing Lift, Can and Square teleoperation demos:

- **P0:** replay stored actions from stored initial states (checks the simulator).
- **P1:** discard actions; track the recorded end-effector poses with the new action converter.
- **P2:** add object-centric transforms to new layouts.
- **P3:** make virtual thumb and index points from the teleop gripper pose, at 30 Hz with noise at plausible tracking error, and run the whole hand pipeline.

At each rung report replay yield, pose error and, at P3, policy success with matched frames and training budget against the unprocessed teleop data. Preregister the gate, for example P3 within 10 pp of teleop with its interval, or else no human-versus-anything claim on that task.

**What the control cannot test:** real tracking errors (biased and correlated, not independent noise), human grasp choice, human speed and reachability. Passing is necessary, not sufficient. Add an observed-hand check: tracking error against fiducial or motion-capture ground truth. Word any negative result as "this pipeline on this data", never "human data is inferior". I found no published positive control of this form, from one search only.

## Feasibility on one M4, 16 GB

- **Likely feasible:** pose arithmetic, CPU MuJoCo replay without rendering, and the same small state policies as Phase 4. The disk had 183 GB free.
- **Avoid:** running heavy hand or object reconstruction models, inpainting, video-model or large-scale RL pipelines. Use dataset annotations, or fiducials with a lightweight hand tracker.
- **Runtime:** not estimated here. Time P0 to P1 on a few episodes after the current experiment ends, then budget from that and the Phase 4 logs.

## Recommended minimal pipeline

1. **Gate (no new data).** P0 to P3 on Lift and Can; Square as a stress test. Needs approval, since it trains new policies.
2. **Source data.** If the gate passes, record about 10 to 20 hand demos each of Lift and Can with fiducials and two calibrated phone cameras (approval needed). HOT3D or DexYCB can test the converter, but neither is a matched Can-to-bin set.
3. **Convert** at L0 and L1, with constants frozen on separate pilot clips.
4. **Replay, filter, expand** with MimicGen-style transforms. Count source demos, not generated trajectories, as the human sample size.
5. **Compare** at matched source count and frames: retargeted human, teleop through P3, unprocessed teleop, Phase 4 controller data. Training seed is the unit; shared source demos are a dependency to model.
6. **Square** only if Can works, with any L3 insertion reported separately.

**Main failure points:** object pose availability and accuracy; monocular hand depth; grasp infeasibility; insertion tolerance; low replay yield selecting only easy demos; a tiny source set confounding diversity with quality; the gate itself failing.

## Honest novelty

- **Not new:** hand-to-gripper mapping, object-centric transforms, simulation replay filtering, and zero-robot-data learning from human video.
- **Possibly new:** a controlled study that measures retargeting loss with a teleop positive control, accounts for the origin of every frame, and compares against program-generated data on matched state-based benchmarks. This is an untested gap from a short search, not a priority claim.
- **Claim limits:** simulation only; self-recorded tabletop clips are not evidence about large egocentric corpora or about their economics.

This is better suited to a follow-up study than to the current workshop paper.

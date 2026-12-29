# Real human manipulation data: what is usable on one M4 Mac, $0

Checked 2026-12-23 from web pages, file listings and HTTP headers. No dataset file was downloaded and nothing was trained. "Not stated" means the pages read did not say, not that the thing is absent. Sizes are as each source reports them.

## Bottom line

- **Humans using their own hands, numbers only (no video):** **HO-Cap** is the best small candidate because it has hand *and* object poses and a pick-and-place task. **EgoSteer** label subsets give wrist and fingertip trajectories in under 1 GB each, without object poses. **HOT3D** single clips (about 100 MB) have both, under a custom license, with can-like objects reported.
- **Humans teleoperating a real robot:** **robomimic Can (Real)**: Franka, 7-D OSC actions, 200 demos, 5.6 GB. Images, but no listed object poses, so the pose-reading scripted controller cannot run on it.
- **No dataset found gives matched real human-hand demos, a sim counterpart and our task.**
- **Offline action error cannot stand in for closed-loop success.**

## A. Humans doing the task with their own hands

### A1. Annotations and task fit

| Dataset (link) | Numeric hand data | Object poses / meshes / contacts | Can-like or cube-like pick-and-place |
|---|---|---|---|
| [HO-Cap](https://irvlutd.github.io/HOCap/) | MANO hand poses | 6D poses, meshes | 28 pick-and-place sequences; can or cube not confirmed (objects shown only as images) |
| [HOT3D](https://facebookresearch.github.io/hot3d/) | MANO and UmeTrack, motion capture | 6D poses, scanned meshes | Pick up, observe, put down. A garbled search snippet of the object list names soup, parmesan and tomato-sauce cans; not verified. No cube confirmed |
| [DexYCB](https://dex-ycb.github.io/) | MANO, 21 3D joints (search summary) | 6D poses, YCB meshes | **Yes objects:** master chef, tomato soup, tuna and potted meat cans, wood block, foam brick ([toolkit](https://github.com/NVlabs/dex-ycb-toolkit)). Grasp and handover; placing not listed |
| [EgoSteer](https://huggingface.co/datasets/EgoSteer/EgoSteer-Egocentric) | World-frame wrist pose (both hands), five fingertips each, head camera matrix | None | Not stated; aggregate of many sources |
| [Apple EgoDex](https://github.com/apple/ml-egodex) | Wrists, fingers, upper body, camera pose (ARKit), optional confidences | No object poses | Has a `basic_pick_place` task; can or cube not stated |
| [Microsoft HoloAssist](https://holoassist.github.io/) | Headset hand tracking | None listed | No: collaborative assembly and device tasks (GoPro, coffee machine, furniture) |
| [Ego4D](https://ego4d-data.org/docs/start-here/) | Not stated on the page read (there is a "Hands & Objects" benchmark) | 3D object poses not stated | Not stated |
| [Ego-Exo4D](https://docs.ego-exo4d-data.org/annotations/ego_pose/) | 21 3D joints per hand, triangulated; 4.4M annotations ([paper](https://arxiv.org/html/2311.18259)) | 2D object masks; no object pose stated | Not stated; 43 skilled activities |
| [EgoMimic](https://huggingface.co/datasets/gatech/EgoMimic/tree/main) | Aria hand tracking | None described | Toy into bowl |
| [OakInk2](https://oakink.net/v2/) | 3D hands | 3D objects, affordances | Not stated; bimanual complex tasks |
| [TACO](https://taco2024.github.io/) | Hand meshes | Object meshes | Not stated; bimanual tool use |

### A2. Access, size, license

| Dataset | Tiny subset alone? | Size | Application or agreement | License |
|---|---|---|---|---|
| HO-Cap | **Yes**: separate zips | calibration 19.6 KB, models 52.5 MB, poses 23.8 MB; one subject with images 3.2–20.6 GB | None seen (public Box links) | Project page CC BY 4.0; a search summary of the NeurIPS paper says CC BY-NC 4.0. Resolve first |
| HOT3D | **Yes**: one clip per tar, or one sequence | clip 70–111 MB; object models 137 MB ([mirror](https://huggingface.co/datasets/bop-benchmark/hot3d/tree/main)); mirror 762 GB | License agreement applies; official site asks for email, links expire in 14 days | HOT3D custom license; MANO has its own terms |
| DexYCB | Yes: per subject | about 12 GB per subject; 119 GB all | None stated | CC BY-NC 4.0 |
| EgoSteer | **Yes**: by folder | labels: TACO 0.22 GB, OakInk2 0.12 GB, HoloAssist 0.87 GB, EgoDex 25.8 GB; whole repo 3.71 TB | No gate seen for labels; source video needs each source's registration | Per subset: TACO and OakInk2 CC BY-SA; HoloAssist CDLA-Permissive; EgoDex and EPIC labels CC BY-NC; Egocentric-10K/100K Apache video, CC BY labels |
| EgoDex | Test set only as a small unit | test 16 GB; train 5 × ~300 GB (`basic_pick_place` in Part 2); 829 h, 194 tasks ([paper](https://arxiv.org/abs/2505.11709)) | None stated | CC BY-NC-ND (no sharing of retargeted derivatives without checking) |
| HoloAssist | Not stated; hand data is one tar | hands.tar 219 GB; labels 111 MB; 169 h | None stated | CDLA v2 (permissive) |
| Ego4D | Yes: by benchmark or video | 7.1 TB primary; annotations ~2 GB | **Signed license, ~48 h approval**; credentials expire in 14 days | Custom Ego4D terms |
| Ego-Exo4D | Yes: by take ID | annotations 10.5 GB; ego-pose pseudo-labels 138.6 GB; 1,286 h | **License agreement, ~2 days** ([page](https://docs.ego-exo4d-data.org/download/)) | Custom; terms not read |
| EgoMimic | One whole HDF5 | 23–46 GB per file; 243 GB | None seen | None listed |
| OakInk2 | Not stated | a mirror lists 2.13 TB | Not stated | Official page: not stated |
| TACO | Not stated | not stated (~2.5K sequences) | None stated | Dataset license not stated |

Also open: [HumanEgo](https://github.com/TX-Leo/HumanEgo) (Aria hands; two recordings ~1.2 GB; serve-bread and water-flowers; code noncommercial, data license not stated); [EgoWorld](https://huggingface.co/datasets/haoyang-li/EgoWorld) (MANO, 35 MB, two episodes, Apache 2.0, requires a Hugging Face click-through; desk tidying and folding); [RH20T](https://rh20t.github.io/) (human videos paired with robot runs, no hand poses listed, smallest RGB configuration 26 GB). [Phantom](https://phantom-human-videos.github.io/) and [EgoZero](https://egozero-robot.github.io/) report Franka policies from human data only; no data release stated. [UMI](https://umi-gripper.github.io/) is in between (own hands holding a gripper); no dataset size or license on its page.

### Retargeting a hand to a Franka-style gripper

1. Wrist or thumb–index midpoint → end-effector pose, with a fixed rotation offset.
2. Thumb–index distance → gripper open or closed (about 8 cm maximum opening).
3. World frame → robot base frame: choose a table plane and workspace origin.
4. Resample to 20 Hz, convert to OSC delta actions, clip, check reachability.
5. Re-place the object in sim from its pose. Without object poses (EgoDex, EgoSteer, HoloAssist), the start and goal must be guessed from where the hand closes and opens, which builds success into the test.
6. Image policies would also need the hand removed and an arm rendered (as in Phantom). Not included here.

### Is a matched pick-and-place comparison possible on 16 GB?

**Partly.** Retargeted hand trajectories and the scripted controller can get the same object start and goal poses in robosuite and be compared on replay success. This is CPU kinematics. It is not a matched training-data comparison: objects, layout and goals differ from Can, the sequence count is too small for the BC learning curves, and replay is simulated.

## B. Humans teleoperating real robots

| Dataset | Robot | Observations / actions | License | Size | Compatibility |
|---|---|---|---|---|---|
| [robomimic real](https://robomimic.github.io/docs/datasets/robomimic_v0.1.html): Lift, Can, Tool Hang; 200 demos each, one operator | Franka | Front RealSense SR300 + wrist D415; proprio; 7-D OSC at 20 Hz ([paper](https://arxiv.org/abs/2108.03298)). No object observations listed | MIT on the Hugging Face card for the sim repo; real files: not stated | 2.0 / 5.6 / 61.2 GB, live over HTTPS (plain HTTP gave 503 for Can and Tool Hang) | **High** for actions and proprio; none for state policies |
| [DROID](https://droid-dataset.github.io/droid/the-droid-dataset) | Franka Panda | 3 cameras, proprio; joint and Cartesian actions | Not stated on pages read; [LeRobot droid_100](https://huggingface.co/datasets/lerobot/droid_100) tagged MIT | 1.7 TB; droid_100 2 GB (RLDS) or 464 MB (LeRobot) | 100 episodes over 47 tasks: too thin per task |
| [BridgeData V2](https://rail-berkeley.github.io/bridgedata/) | WidowX 250 | Cameras, 5 Hz; 50,365 teleop + 9,731 scripted | CC BY 4.0 | Not stated | Different arm; has both human and scripted real data |
| [Open X-Embodiment](https://github.com/google-deepmind/open_x_embodiment) | Many | Varies | Code Apache 2.0, other materials CC BY 4.0 | Not stated | Aggregation; pick a member dataset |
| [LeRobot svla_so101_pickplace](https://huggingface.co/datasets/lerobot/svla_so101_pickplace) | SO-101 | 2 cameras, 6-D joints, 30 fps | Apache 2.0 | 86 MB, 50 episodes | Easy to load; different arm |

## C. Sim counterparts of real data

- [SimplerEnv](https://github.com/simpler-env/SimplerEnv): sim twins for Google Robot and WidowX (MIT); needs an NVIDIA GPU.
- robomimic sim versus real Can/Lift is the closest pairing: same arm and action space, setups matched "as closely as possible", but not scene-exact and no real object state.
- [Sim-and-real co-training](https://arxiv.org/pdf/2503.24361) collects paired data; no public paired Franka release was confirmed. No matched LeRobot sim/real pick-and-place pair was found in one search.

## Free remote real-robot evaluation

- [RoboArena](https://robo-arena.github.io/) is the only candidate found: you host a policy server and volunteers run it on DROID robots; the [paper](https://arxiv.org/pdf/2506.18123v1) describes sponsored free evaluations. **Current availability, budget and undergraduate eligibility are unconfirmed:** the site rendered no content, and a secondary source says it runs "through Dec 2026". It targets generalist image policies ([repo](https://github.com/robo-arena/roboarena)), a poor fit for a narrow Can policy.
- [RoboChallenge](https://robochallenge.ai/) offers online robots; open status and cost not confirmed.

Plan as if neither is available.

## Does offline action error predict closed-loop success?

- [robomimic](https://arxiv.org/abs/2108.03298), simulation: choosing the checkpoint by lowest validation loss gave policies 10% to 100% worse than the best checkpoint.
- [SIMPLER](https://arxiv.org/html/2405.05941v1), Table I, six Google Robot checkpoints: validation MSE had Pearson r = 0.308 and rank violation (MMRV, lower is better) 0.375, against 0.924 and 0.056 for its best simulator.
- [Cowling 2026](https://arxiv.org/abs/2611.00283) (preprint, abstract only; SO-101, 930 real rollouts): held-out error tracked success within a policy no better than demo count, showed no correlation across seeds trained on the same data, and misranked policies.

Offline error on real data is a diagnostic, never a success rate.

## Egocentric video versus synthetic video on 16 GB

- [Wan 2.1 T2V-1.3B](https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B) (Apache 2.0) states 8.19 GB VRAM and about 4 minutes per 5 s 480p clip on an RTX 4090. It was not verified on Apple silicon; expect much slower.
- Generated video has no actions or object poses; a hand tracker would have to recover them with unknown error.
- A tiny pilot could only ask whether extracted hand motion looks kinematically like HO-Cap or EgoSteer hands. It cannot show training value. **Not recommended now.** Numeric annotations avoid video processing altogether.

## Ranked compatibility matrix

Judgment scores, 3 good, 0 none. "Data" counts object poses as well as hand or action data.

| Rank | Dataset | Real human data | Data | Match to study | Fits Mac | License/access | Total |
|---|---|---|---|---|---|---|---|
| 1 | HO-Cap | hands | 3 | 2 | 3 | 2 | 10 |
| 2 | robomimic Can Real | teleop | 2 | 3 | 3 | 1 | 9 |
| 3 | HOT3D clips | hands | 3 | 1 | 3 | 1 | 8 |
| 4 | EgoSteer TACO/OakInk2 labels | hands | 2 | 0 | 3 | 2 | 7 |
| 5 | DexYCB | hands | 3 | 1 | 2 | 1 | 7 |
| 6 | EgoDex test | hands | 2 | 1 | 2 | 1 | 6 |
| 7 | droid_100 / SO-101 | teleop | 1 | 0 | 3 | 2 | 6 |
| 8 | Ego-Exo4D, Ego4D, HoloAssist, EgoMimic | hands | 1–2 | 0 | 0–1 | 1 | 2–5 |

## Smallest meaningful experiment

### Primary (human hands): retarget HO-Cap pick-and-place and replay in sim

- **Question:** given the same object start and goal poses, how often does a retargeted human-hand trajectory complete pick-and-place in robosuite, compared with the LLM-written scripted controller?
- **Gate:** after approval, fetch calibration, models and poses (about 76 MB). Confirm that the pose archive holds hand and object poses with sequence labels, that pick-and-place sequences can be identified, and that the license is clear. The toolkit names `poses_m.npy` and `poses_o.npy`; the archive contents are unverified. If the gate fails, one subject is 3.2–20.6 GB.
- **Protocol:** fix the retargeting rule on non-test sequences, freeze it, then replay each test move once per method, with objects approximated by their meshes or a matching primitive.
- **Analysis:** paired success difference (controller minus human), interval clustered by subject; failure stage (reach, grasp, lift, place). The number of individual object moves is unknown until inspected.
- **Cost:** under 0.5 GB disk on the gate route, under 25 GB with one subject. CPU only; replay expected in minutes (not measured). Most of the work is code. Run after the current heavy experiment.
- **Could not show:** that human-hand data trains a better or worse policy; anything about real robots or egocentric vision (the poses come from a calibrated multi-camera rig); generality beyond a few subjects and objects. Low human success may reflect the retargeting rule, not the person.

### Companion (teleoperation): does sim human data resemble real human data?

- **Question:** on Can, how do real-human, sim-human and sim-scripted demos differ in length, action size, smoothness, pauses, gripper timing and variability?
- **Data:** Can Real, 5.6 GB download, about 6 GB disk. Only actions and proprio are needed; partial HTTP reads might skip images (untested). No training.
- **Analysis:** metrics fixed in advance; bootstrap intervals over demos, labelled descriptive (one operator per source). Check action scaling and frames first.
- **Could not show:** that either data gives better policies or that anything transfers. Real versus sim also confounds operator, interface, friction and layout.

### Optional scale-up

If the HO-Cap gate fails on objects, a few HOT3D clips containing cans (about 100 MB each) are the fallback, after the author accepts the license.

## Decisions for the author

1. Approve the 76 MB HO-Cap gate download, the 5.6 GB Can Real download, both or neither.
2. Any license agreement (HOT3D, Ego4D, Ego-Exo4D, MANO) is the author's to accept.
3. Treat any result as a separate extension with a narrow claim, not a change to the current paper.

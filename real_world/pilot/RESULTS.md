# Pilot results: human hand paths against an AI-written program (2026-12-23, simulation only)

Protocol: `PREREGISTRATION.md` (commit ef3819e). Numbers: `results.json`, `test_*.json`. 20 test moves, 5 people, one run each.

Correction: the preregistration says six test people. Subject 8 had no usable move, so there were five. No result changes.

| Source | Successful demonstrations | Lifted 4 cm | Median goal error |
|---|---|---|---|
| AI-written program (closed loop, exact simulator state) | 20/20 | 20/20 | 0.2 cm |
| Human hand paths, retargeted (open loop) | 3/20 | 5/20 | 4.9 cm |
| Human hand paths + object-informed correction | 9/20 | 11/20 | 2.5 cm |

Paired, exact McNemar: program against hand, 17 to 0 discordant, +85 points, p = 1.5e-05; against corrected hand,
11 to 0, +55 points, p = 0.001. Moves cluster within five people, so p-values are descriptive.

Secondary: tall objects (11 moves): hand 0, corrected 3, program 11. Flat (9): 3, 6, 9. Travel at least 5 cm (7): 3, 3, 7.
Mean tracking error of the hand replays: 0.7 cm (corrected: 0.9 cm). Attempt length: 948 control steps (hand, played at
0.15 of real speed) against 72 (program). No person generated new data; no policy was trained.

## What this supports
In these scenes, turning recorded hand movement into successful robot demonstrations was far harder than having an AI
write a controller. Retargeting, not collection, was the bottleneck.

## What it does not support
- That human data is worse than synthetic data. The program reacts to the object; the replay cannot.
- That the program's data trains better policies. Not tested.
- Anything about egocentric video, real robots, or cost at scale.

## Why the hand arm is handicapped
1. Open-loop replay against closed-loop control with perfect state.
2. The converter alone lost 14 of 40 good teleoperation demonstrations (21 of 40 with 1 cm noise).
3. The gripper stays vertical, so side grasps on tall objects cannot be copied (hand 0 of 11). This is our design choice.
4. Objects are boxes; HO-Cap objects and masses are not reproduced.
5. The program was written by the same AI that ran the study, on an easy task where it is at ceiling.

## Not measured (requested, not possible here)
Training efficiency, generalisation and policy performance across checkpoints need policies, and there are too few
converted demonstrations (3 to 9) to train any. Trajectory diversity and state-action coverage were not computed:
three successful hand replays cannot support a comparison. No teleoperation or hybrid-training arm exists on these scenes.

## Downloads (all free, no account or licence click; HO-Cap page states CC BY 4.0, one search summary says CC BY-NC)
From utdallas.box.com: calibration.zip 10.5 KB, models.zip 55 MB, poses.zip 25 MB, plus about 0.4 GB transferred by
partial reads of labels.zip and the per-person archives (task labels and hand joints only; no images kept).

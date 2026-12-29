# Pilot preregistration: retargeted human hand paths against an AI-written program

Written 2026-12-23, before any test-subject move was replayed. Authorised by the author's "Phase 4 Extension"
directive (at most four hours of computation, $0). Simulation only.

## Question
On identical simulated pick-and-place tasks rebuilt from real human moves, how often does each source produce a
successful demonstration? This measures **conversion into demonstrations (yield)**, not the training value of the data.
No policy is trained: 20 test moves are too few for a training comparison that could mean anything.

## Data
HO-Cap (CC BY 4.0): hand joints and object poses of people moving objects by hand, from a calibrated multi-camera
rig. It is human hand data, not purely egocentric data: the labels come from the whole rig, not a head camera alone.
Pick-and-place recordings only. A move is one object lifted at least 5 cm and set down within 3 cm of its start
height, object width at most 7 cm (`segment.py`). 34 moves. Subjects 1-3: 14 development moves. Subjects 4-9:
20 test moves. Each object is replaced by a box of its bounding size (400 kg/m^3); start and goal come from the data.

## Arms
| Arm | What it may use | Loop | Label |
|---|---|---|---|
| hand | thumb-tip and index-tip paths; object start/stop times; table frame | open | retargeted human |
| hand_assisted | also object centre, narrow-side direction and height at the grasp | open | human + object-informed correction |
| ai | simulator state at every step (`program.py`, written by Claude from development moves) | closed | AI-written program |

Every arm: same scenes, controller, action space and success test (lifted at least 4 cm, ends within 3 cm of the goal,
gripper off). The added approach from home and gripper dwell steps are counted separately in the results.

**The comparison is not symmetric.** The program reacts to the object; the hand replay cannot. A gap therefore mixes
data source with feedback, and with the gripper's inability to copy human grasps. It must not be read as human data
being worse.

## Development already done (development moves only)
Converter: 10 settings of speed, gripper lead and closing time; frozen at speed 0.15, lead 1, close 12. Also on
development moves: a frame-rate bug fixed (30 Hz had been read as 10 Hz) and the assisted arm's grasp-height limit
added. Program: one version (13 of 14). Hand: 4 of 14; assisted: 6 of 14.

## Positive control (seen before this document)
robomimic Can teleoperation demos reduced to two virtual fingertip paths, same converter and constants:
demos 0-19: 17/20. Demos 20-59: 26/40, and 19/40 with 1 cm Gaussian noise on the fingertips. The converter itself
therefore loses about a third of good demonstrations on unseen demos, in a different scene from the pilot.
No pass threshold was set in advance, so the control is used to bound interpretation, not as a gate.

## Analysis (test moves)
Primary: paired success, hand against ai: counts, difference in proportions, exact McNemar two-sided p.
Secondary: hand_assisted against ai, same statistics; lifted; goal error; moves with travel of at least 5 cm;
tall (height at least 8 cm) against flat objects; per subject. Moves from one person are not independent and there are
only six test subjects, so p-values are descriptive. Each arm is run once per move; simulator reruns can differ slightly
because robosuite randomises the controller's rest posture, so no rerun replaces a first result.

## Rules
All arms and moves reported. No constant or code change after the first test run; any later run is labelled
exploratory. No claim about real robots, training value, or human data in general.

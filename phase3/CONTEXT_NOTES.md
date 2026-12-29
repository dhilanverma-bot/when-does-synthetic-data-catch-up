# Data quality, substitution and compute: framing for the final write-up

Written 2026-12-22, while the preregistered runs were still going and before any Phase 3 success score was read.
This file changes no hypothesis, arm, test or stopping rule in `PREREGISTRATION.md`. It is interpretation and related work.

## Framing

Three questions: data quality (are demonstrations accurate, complete, consistent, useful), substitutability
(can machine-generated demonstrations supplement or replace human ones), compute (can longer training close a gap).
The paper tests the second and third. The first is motivation and discussion only.

## What our own evidence does and does not support

| Claim under consideration | Status |
|---|---|
| Relabeling failed attempts helps | Supported in Phase 1's 2D toy tasks (+5.9 [+4.1, +7.7] points). Relabeling is established (HER, GCSL). Says nothing about robomimic. |
| Observation timing matters | Supported for a train/test **mismatch**: policies trained on published data lost 19 and 22 points under current-pose observations. Training and testing both corrected did not differ significantly from both lagged after Holm correction. So not "the timing error degrades the data". |
| AI-written-controller demos were worse at 60k steps, inconclusive at 200k | Supported as exploratory Phase 2 results. |
| Longer training changes the gap | Not yet tested confirmatorily. Phase 3. |
| "Provenance alone does not determine training-data value" | Consistent with the above, but not demonstrated: we never crossed provenance with quality measures. State as a hypothesis. |

## Human data as an imperfect benchmark

Human demonstrations are the reference here, not a gold standard. Each item below is a property to measure, not
automatically a defect.

- Operator proficiency varies, and mixed-quality human data is harder to learn from for several algorithms
  (Mandlekar et al. 2021). Our runs use the proficient-human sets only, so we do not test this.
- DROID reports 76k successful episodes and about 16k marked not successful, which are released but not counted in
  the headline size (Khazatsky et al. 2024). Excluding them from imitation is a sensible choice: cloning a failure
  copies it. Whether they carry useful information depends on the method. We did not audit DROID.
- MimicGen likewise keeps only successful generations (Mandlekar et al. 2023). Success filtering is common to human
  and synthetic pipelines, so it is not a point in favor of either.
- The published robomimic files carry the observation-timing behavior described in robosuite issue 841 / PR 845
  (not our discovery). It comes from the simulator, so it affects generated data too unless corrected.
- Latency between observation and action matters on real hardware: UMI reports that train/test timing mismatch can
  cause large drops on dynamic tasks, and matches latency at inference (Chi et al. 2024).
- More data or more state diversity is not always better; action consistency matters (Belkhale et al. 2023).
  Curating, meaning removing, demonstrations can improve policies (Hejna et al. 2025; Agia et al. 2025).
  Adding poorly matched data can hurt (Saxena et al. 2025).

**Data versus information.** Frames are not a unit of learning information. Our arms are matched in frames, which
controls training-set volume and nothing else: not state coverage, action consistency or strategy variety.

## Possible advantages of generated data, and their limits

| Possible advantage | What we have | Limit |
|---|---|---|
| Exact, consistent action labels | Controller actions are the commands executed | A scripted controller may cover one narrow strategy |
| Explicit success labels | Simulator check, failures recorded at collection | Needs a checker; a real scene has no free one |
| Controllable diversity and recovery behavior | Not tested | Has to be written or generated, then verified |
| Reproducibility | Code and seeds regenerate the data | Holds in this simulator only |
| Lower marginal cost | Authoring time and tokens recorded per controller; CPU time recorded | No human-collection cost measured by us; no economic superiority claim |
| Synchronization control | We choose the observation convention | The choice must match deployment |

Against these: simulator fidelity, contact calibration, coverage, extra training compute, and the need for
real-world grounding, which we do not test.

## The Bitter Lesson

Sutton argues that general methods that use more computation win over methods that build in human knowledge.
Extending this to *data* (computation that generates and verifies experience displacing collected demonstrations)
is our hypothesis, not Sutton's claim and not a result. Note the tension: a hand-shaped scripted controller builds
in task knowledge. It is not by itself "scaling computation".

## Related work and what it does to novelty

- **SynthDemo-RL** (Kingetsu et al., arXiv:2609.21650, Sep 2026) is the closest work found. An LLM tunes a scripted
  teacher; synthetic and human demonstrations are compared at matched policy, training budget and episode count
  (reported 56.7 vs 97.7 success on LIBERO), and RL then recovers the gap. So "AI-guided synthetic demonstrations
  are worse than human ones at a matched budget" is **not new**. In the part read, training length is not varied
  for the behavior-cloning comparison.
- Mandlekar et al. 2021 already show that stopping point and checkpoint choice strongly affect robomimic results.
- What may remain ours: a preregistered test of whether the human-versus-controller gap *changes with training
  steps*, with several independently written controllers. One search found no paper answering this; that is not
  proof that none exists.

## Sources and how far each was checked

Read in part by a fetching subagent; statements above come from verbatim text or the abstract unless noted.

| Key | Source | Depth |
|---|---|---|
| mandlekar21 | arXiv:2108.03298, CoRL 2021 | abstract and first part of text (checkpoint-selection point from a summary) |
| droid | arXiv:2403.12945 | episode counts verbatim; reason for filtering not verified |
| belkhale23 | arXiv:2306.02437 | abstract and introduction |
| hejna25 | arXiv:2502.08623, RSS 2025 | abstract only |
| agia25 | arXiv:2506.19121, CoRL 2025 | abstract only |
| maddukuri25 | arXiv:2503.24361 | abstract and results table (not cited above yet) |
| mimicgen | arXiv:2310.17596 | filtering statement verbatim |
| saxena25 | arXiv:2506.13536 | first part of text; "can hurt" from a summary |
| umi | arXiv:2402.10329 | mismatch statement verbatim; success numbers from a summary, so not quoted |
| synthdemo | arXiv:2609.21650 | first part of text verbatim; appendix not read |

Not used: unverified community bug reports about DROID annotations.

## Integration, after results

- Workshop paper: one short related-work paragraph (SynthDemo-RL, Mandlekar, curation work), one limitation sentence
  on frames versus information, and the Bitter Lesson as a hypothesis in the discussion. Retitle if needed.
- Report: the framing, both tables, and the longer related-work discussion.
- Before citing: build BibTeX from the arXiv pages and re-check each author list.

# Post-Phase 4 assessment (2026-12-23, provisional)

Written while Phase 4 runs were in progress. No Phase 4 result was looked at for this, and nothing new was launched.
Directive: `../POST_PHASE_4_RESEARCH_ROADMAP.md`. Sources: `LITERATURE.md` (pages read as tool extractions, none in full).

## Recommendation
**Launch nothing now. Finish and publish the current paper.** The one extension worth keeping is a narrow
verification study (section 7), for a separate paper, to be decided after Phase 4 is written up.

## 1. What Phases 1 to 4 establish
| Phase | Established | Not established |
|---|---|---|
| 1 (2D maze and basketball, toy) | Relabeling failed attempts helped, also at matched data volume. Loop cutting plus verification helped (volume confounded). Accurate landing labels beat pass/fail | Failure-targeted maps (not after wall-count control); adaptive sampling (weak sampler inconclusive, sharp sampler not supported, worse in basketball); concentrated verifier errors (inconclusive, unequal bad data); source interaction is exploratory |
| 2 (Can, Square, 5 seeds, 60k) | At 60k steps, controller data was about 39 pp below human data at equal frames. Object-pose timing changed results. Adding controller data to less human data did not help (exploratory) | Whether this held at more steps (follow-up inconclusive); cause |
| 3 (130 runs, 10 seeds, 3 programs per task) | The gap narrowed by 46 pp (Can) and 44 pp (Square) from 60k to 200k. Noninferiority at 200k on Can only | Square noninferiority; parity with the best human step (exploratory: -10.8 and -20.2 pp); why |
| 4 (150 runs) | Pending | Pending: fair selection, noise ablation, BC-RNN |

Phase 3's narrowing came partly from human-data policies getting worse after their peak.

## 2. Gap analysis of the new hypotheses
| Hypothesis | Our evidence | Status |
|---|---|---|
| A. Generation is becoming a commodity | We measured generation cost for one kind of generator in two known simulated tasks. Nothing on markets, contracts or margins | Not addressed; keep industry claims out unless sourced |
| B. Independent verification matters | Success was checked by robosuite's human-written criterion, not by the generating model. Phase 1 simulated verifier errors. No physics or robustness verifier in robosuite | Partially |
| C. Volume scales known cases, misses unknown ones | No held-out perturbation tests. Phase 1 failure-sampling results were null or negative | Not addressed |
| D. Human expertise is a bottleneck | No expert condition exists, so none can be compared | Not addressed |
| E. The moat migrates | Conceptual only | Not testable with this design |

### Human involvement (audit)
| Component | Who |
|---|---|
| Demonstration programs | AI-written (Claude Opus 5.6), no human code edits |
| Repair from failure logs | Automated: failed final states fed back, at most 6 versions; 1 to 3 used. Development success went 0 to 20 of 20 (Can b, c), 12 to 20 (Square b, c), 12, 12, 20 (Square a); Can a passed first time |
| Task prompt, scope, budget, approvals, writing directives | The author, with AI drafting of prompts and design |
| Simulator, tasks, success criteria, human demonstrations | Existing human-built (robosuite, robomimic) |
| Experiment design, code, debugging, analysis, drafting | AI (Claude Code), not yet verified by a person |

So the pipeline is **not fully autonomous**, and no condition is "expert-guided". The repair record already shows an
agent improving its controller from failure logs; it does not show corrective data improving a policy.

### Generation economics measured so far (Phase 3 programs b and c, one CPU core each, 20 Hz)
| Item | Value |
|---|---|
| Model calls per program | 2 (94 to 194 s in total, 10,500 to 22,900 output tokens) |
| Collection | 300 attempts, 300 accepted, 646 to 823 s for 0.67 to 0.91 simulated hours |
| Compute per simulated hour | about 910 to 980 core-seconds |
| Storage (compressed, state only) | about 14 MB per simulated hour |
| Human engineering time | not measured |

Straight-line extrapolation, **not tested**: 100 h needs about 27 core-hours and 1.4 GB; 1,000 h about 260 core-hours
and 14 GB; 10,000 h about 2,600 core-hours and 140 GB. This is marginal generation only. It omits engineering,
authoring new tasks, training, evaluation and checking, and images would cost far more. More hours from the same
program are also not more information. Cost to reach a target policy success rate cannot be computed yet.

## 3. Literature and novelty
- **Verification:** partly done. "Successful, but Lucky" (arXiv 2612.36489, preprint, 2026-12-22) already filters
  robosuite Square demonstrations by robustness replay with state-based BC-RNN. The three-verifier by three-size grid
  was not found.
- **Failure coverage:** partly done. Feedback-targeted and LLM-generated data helping is established. An equal-budget
  comparison of static, randomized, LLM-proposed and feedback-driven generation across held-out splits was not found.
- **INTACT-Zero:** a project video page claiming simulation-only training transfers to four real tasks. No paper link,
  success rates, trial counts or peer review were found. Not citable for quantitative claims.
- **Matters for the current paper:** our noise ablation is a known technique (DART, CoRL 2017; MimicGen's action-noise
  appendix). Cite both and call it a check, not a finding. A November preprint (arXiv 2611.11947) reports that the
  value of one data source against another on Can and Square depends on the evaluation time limit; we logged only
  success within 400 steps, so state that as a limitation.

## 4 to 6. Candidates, ranked
| Rank | Extension | Contribution if it works | Machine time (7 cores) | Engineering and risk | $ |
|---|---|---|---|---|---|
| 1 | Robustness filtering of AI-written demonstrations, matched counts | Replication and extension to LLM-controller data | about 1 to 2 days | Moderate. Verifier may reject too few or too many; close prior work | 0 |
| 2 | Failure-driven vs randomized generation, held-out splits | A controlled comparison not found in the search | about 4 to 7 days | High. Many arms; held-out leakage; few perturbation knobs may make "LLM-proposed" the same as random | 0 |
| 3 | One new AI-authored task | Generality, weakly (n = 1) | about 1 to 2 days per variant | High validation cost; no human baseline exists, which removes our central comparison. **Not recommended** | 0 |
| 4 | Verifier by size grid at 100, 1,000, 5,000 | Fuller version of rank 1 | about 1 week | Fixed training steps make size effects hard to read; 5,000 adds little if diversity is fixed | 0 |

Times are rough estimates from current run durations. "$0" means no extra spending; model calls use the existing subscription.

## 7. Minimal extension (rank 1)
Square and Can; one pool of at least 1,500 candidates per task from programs a, b, c **with execution noise**, because
the clean programs succeed 300 of 300 and a success filter would reject nothing. Arms: random success-passing subset vs
robustness-passing subset, at 200 and 1,000 trajectories; MLP; 10 seeds; 200k steps. 80 runs.

## 8. Comprehensive extension
Add an orientation and contact verifier (only if defined before any policy result and it rejects a real share), BC-RNN,
a held-out perturbation family, and then rank 2. About one to two weeks of machine time. Not recommended now.

## 9. Draft preregistration for the minimal extension (**draft only, not in force**)
- **Hypothesis:** at equal trajectory count, policies trained on robustness-passing demonstrations succeed more under
  unseen physical perturbations than policies trained on random success-passing demonstrations.
- **Verifier:** replay each candidate's actions from its initial state under 10 draws of object mass and friction;
  accept if it succeeds in at least 8. Ranges and threshold are fixed from a pilot that trains no policy.
- **Gate:** run only if the pilot rejects 10% to 80% of success-passing candidates. Otherwise stop and report that.
- **Evaluation (independent of the filter):** 100 untouched states, nominal and with a perturbation family and draws
  not used for filtering (for example actuation noise and a wider friction range).
- **Primary:** perturbed success, robust minus random, at 1,000 trajectories, per task, paired by seed, 95% t, Holm over 2.
- **Secondary:** nominal success; 200 trajectories; checkpoint chosen on validation states.
- **Confounds recorded:** accepted and attempted counts, length, total frames, initial-state coverage, program mix
  (stratified to be equal), training steps (equal).
- **Precision:** Phase 3 half-widths were 7 to 9 pp at 10 seeds, so effects under about 8 pp will likely be missed.
- **Stopping:** 80 runs; no added seeds, thresholds or sizes after results.

## 10. Would it improve publication prospects?
Little for the current paper. It adds a second question, sits close to a new preprint, and fixes none of the larger
barriers: no person has verified the work, some venues bar mainly AI-written short papers, and the scope is two
simulated tasks and one model's programs. A careful single-question paper is stronger.

## 11. Manuscript structure (title and claims unchanged)
1. Introduction: question and gap. 2. Related work, including noise injection and horizon sensitivity.
3. Tasks, data sources, verification of success, fair selection. 4. Primary result. 5. Training-budget curves.
6. Coverage ablation. 7. BC-RNN. 8. Limitations (state input, simulation, horizon, one model).
9. Conclusion. Future work may name verification and failure coverage without claiming anything about them.

**Broader framing** ("Beyond the Data Moat: Scalability, Verification, ...") is **not supported**: we have not tested
verification quality or failure coverage in manipulation. It can organize open questions in the full report.

## 12. Decision for the author (after Phase 4)
Publish the current study (recommended), or also approve a pilot of section 7's verifier, which trains no policy and
would take a few hours.

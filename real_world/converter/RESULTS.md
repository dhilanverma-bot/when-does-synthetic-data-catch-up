# Converter-improvement pilot: results (2026-12-24)

**The 90% target was not met.** Frozen converter on 100 held-out Can teleoperation demos (100-199), one run:

| Converter | Successes | Wilson 95% | Lifted, then failed | Never lifted |
|---|---|---|---|---|
| Frozen (v1) | 76/100 | 66.8-83.3% | 22 | 2 |
| Pilot (v0), same demos | 66/100 | 56.3-74.5% | 30 | 4 |

Paired: v1 only 14, v0 only 4, exact two-sided p = 0.031 (a secondary comparison).

**What changed.** v0 took release time from when the object stops moving, but the demonstrator lets go and pulls back
while the can is still settling, so v0 carried it back and dropped it short. v1 reads grasp and release from the
fingertip path. It was found by tracing development failures.

**Development.** v0 68/100. v1 succeeded on 14 of v0's 32 failures and 12 of 12 sampled successes (the other 56 were
not rerun). Screened and rejected: waiting for the arm to arrive (0/32), earlier grasp (3/32), slower motion (2/32),
keeping tilt (4/32 alone; 2 of the 18 left after the timing fix).

**Open.** Two traced failures suggest grip problems (the can slipping out during a carry; the gripper knocking the can),
perhaps because tilt is discarded or unrecoverable from two points. Not established.

**Not run.** The 1 cm noise secondary (budget). No HO-Cap run with v1; the HO-Cap pilot results are unchanged.

**Cost.** 7134 of 7200 CPU-s (a few trace entries are approximate), $0, no training. Phase 4's CPU rate showed no drop
in throttled windows; one full-time window early on was about 11% low.

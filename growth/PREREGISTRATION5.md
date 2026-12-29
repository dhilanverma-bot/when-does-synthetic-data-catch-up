# Preregistration 5: do newer language models write more useful training maps?

Written 2026-12-21, before any map was requested from the new models. Local file only.
Motivation: Claude Opus 5.6 and Sonnet 5.6 were announced today with stronger reported spatial ability.

Pools of 60 maps from claude-sonnet-5-5 (already saved, study 3B), claude-sonnet-5-6 and claude-opus-5-6, using the same
prompt, themes, effort setting (low) and acceptance rules, at most 12 calls per model; plus a random pool.
Training and tests as study 3B (static pool arms). New seeds 310-319, paired.

- G1: the claude-opus-5-6 pool beats the random pool on held-out success.
- G2: the claude-opus-5-6 pool beats the claude-sonnet-5-5 pool on held-out success.
- Descriptive: claude-sonnet-5-6 pool; larger-busier success; calls, reported cost, rejected maps, wall density, solvability.

Limits stated in advance: this tests 2D wall layouts only, not 3D modeling, animation or game building; test maps come
from the random generator; one generation session per model; study 3B found no gain for the 5.5 pool.

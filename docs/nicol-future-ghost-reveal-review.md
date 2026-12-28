# Nicol: future ghost reveal policy (review only)

Scope: **Nicol / Diamon ep09 onward**, never current/held ep08 or any earlier
episode. No release, workflow, engine pin, schedule, dialogue or voice file
changes in this review branch. Existing approved footage (including its
Sundel scene) remains untouched.

## Creative rules

A true sudden, first visible hostile ghost reveal gets a brief appropriate
visual treatment, varied between localized shadow, soft RGB wobble/glitch,
and single soft torch dip (as appropriate to the shot), plus one synced
sting when it does not obscure dialogue. A reveal during continued pursuit
or from another camera angle is not another reveal. A ghost already visible
does not disappear to make the effect; lighting still governs visibility.
A quiet, friendly Ara appearance or a deliberately subtle shadow is not
a jumpscare. Preserve natural feet, depth and occlusion; no artificial
brightness to expose the ghost outside a working beam.
Avoid high-frequency/high-contrast fullscreen flashes, repeated flash
patterns and excessive camera shake. No loud sting on ongoing pursuit.
If a dialogue/voice already overlaps, keep speech clear and use existing
authored sound or defer the sting to an audible safe gap.

## Source/plan audit

Every ghost cue, including apparition steps inside a dialogue before/after,
on-screen ghost cast, shadow hints and pursuit cues, can be enumerated:

```sh
python nicol_tools/ghost_reveal_review.py drama_auto/episodes/ep09.json
```

Classify the precise paths (output from this command) in a local review-plan.
Do not paste an unreviewed generic list into a script. Example, for an
episode with precisely one actual revelation at the described path:

```json
{
  "version": "future-reveal-review-v1",
  "episode": "ep09",
  "entries": [{
    "path": "scenes/1/steps/0",
    "classification": "sudden",
    "reason": "First time they see the hostile ghost inside Iqbal's torch beam",
    "mode": "auto",
    "sting": "auto_if_gap",
    "localized_effect": true,
    "natural_visibility": true
  }]
}
```

For authored `do:ghost` steps use the shared engine's `reveal_mode`:
`sudden`, `continuous`, `gentle`, or `gradual`. The plan's classifications
`non_startling`/ `shadow_only` correspond to `gentle` or `gradual` for a ghost step;
cast and pursuit entries may be scene continuity notes, not separate effects.
The shared engine chooses its own effect automatically, not according to
a plan's suggested mode. Use `auto` or note a desired `shadow`, `rgb`, or
`torch` treatment to evaluate at review. The plan's sting can say
`auto_if_gap`, `authored`, or `speech_safe_deferred`; this is reviewed
intent, not permission to generate additional overlapping sound.

Validate the future-only source plan:

```sh
python nicol_tools/ghost_reveal_review.py drama_auto/episodes/ep09.json --plan private-plan.json
```

This does not compile or render; a success means only the source-plan
classification and continuity intent are complete. It never authorizes
publication. Check actual rendered visibility/continuity on the relevant
frames, single bounded effect, speech/sting mix, and all normal SATPAM,
geometry, ASR, QA producer/vision, sound and final output checks.

## Shared engine integration

Nicol's main workflow currently uses the exact Bayu engine pin
`69c3de35b2d7cdec82041a10e61d756e109471f0` plus its local
`nicol_tools/overlay_engine.sh` patches. The future policy is implemented
in a separate Bayu engine review candidate, not in that live pin.
Wait for its source and tests; use a disposable disabled Nicol review
overlay, pin exact reviewed engine bytes, verify all overlay guards and
compile with explicit future threshold `DRAMA_GHOST_REVEALS_MIN_EP=9`.
Do not set this environment variable for production or current ep08.
Keep the common engine's own cue timing/visibility/continuity rules; do not
create another separate reveal engine. A separate engine-pin review and full
Nicol output QA are required before any production activation.

## Test scope

Nine local tests verify the source planner and common engine activation: future valid plan, current
episode rejected, missing cue rejected, repeated effect/sting rejected,
unsafe strobe/visibility rejected, contradictory actual step rejected,
duplicate cue rejected, gradual non-startling allowed, source unchanged, and exact Nicol8/9 opt-in threshold in the shared policy module. Local read-only audit of current
ep08 found nine scenes and existing Sundel cues in source scenes 1 and 7
(zero-based); that source is explicitly outside the new policy. No current
episode or production workflow was modified; no real video render was
attempted in this repo.

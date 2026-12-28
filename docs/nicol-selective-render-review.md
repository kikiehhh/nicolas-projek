# Nicol: selective visual rerender (review only)

This branch does not change production workflow, engine pin, quotas, schedules,
story scripts, published ledger, or voice files. Do not dispatch
`Nicol_yt.yml` while testing this branch. It explicitly checks out and writes
state to `main` even from a manually dispatched branch.

## How the two repos fit

Nicol's production workflow at state commit
`bf83dc95dc2b30ffecf69cd5391be944bd4824ff` checks out the Bayu engine at
`69c3de35b2d7cdec82041a10e61d756e109471f0`, then applies fail-closed local
patches via `nicol_tools/overlay_engine.sh`. A Bayu engine update alone does not
reach this exact production pin. Do not replace that pin until the overlay
and scene-cache candidate are tested together in a separate checkout.

In a disposable Nicol review workspace (disabled upload/production configs),
apply the actual overlay first. Install the shared visual-only cache using the local installer in this
branch. The source engine must be the verified Bayu scene-cache review
candidate at commit `a8c6e2df41d02b28ca36bcef02d8f4c67e85f4c0` in branch
`review/scene-cache-v1-20261229`.

```sh
python nicol_tools/install_selective_review.py \
  --workspace /private/nicol-overlay \
  --common-engine /private/bayu-scene-cache-review \
  --renderer-sha256 ec4ba499eba9bf9acf09766ad565a6327c280616798603989dc1d61d039a45f0 \
  --cache-sha256 64fbabbc4a15a45995ea6976b4e8fe80b732e2cf20d193875a6d0c82e8eedca1
```

The installer compares the pinned Nicol render() function with its exact
known source hash, checks shared source hashes, verifies unchanged audio
prelude and mux suffix, and replaces that function only. All other
Nicol overlay patches remain byte-for-byte. It compiles the merged source
before writing and refuses mismatched input. Never weaken the overlay's
native-feature guards when porting; use a fresh disposable workspace if
installation has already been performed.

Compile the selected authored episode into
`drama_auto_build/auto_epNN.py` via the same documented producer build_module
entrypoint and prechecks, using already-present Gemini WAVs with their exact
identity/provenance sidecars. Missing/wrong identity audio is a hold, not a
reason to approximate or change voice. No external generation is needed
to test this wrapper.

## Offline render candidate

Use the wrapper from this isolated state-review branch:

```sh
python nicol_tools/selective_review.py \
  --workspace /private/nicol-overlay \
  --episode ep08 \
  --cache-root /private/scene-cache \
  --output-dir /private/nicol-review-r1 \
  --workers 4
```

The workspace, cache and fresh (nonexisting) output directory must be
disjoint. The wrapper accepts only disabled Nicol review config, an installed
shared cache/renderer integration, and an explicit compiled module. It
starts the normal strict full-range renderer with locked voices, deterministic
fresh marks and geometry/SFX checks. It strips inherited API/upload credentials
and render policy overrides. Cache is isolated under `cache-root/nicol`, never
under Bayu or in a public release or GitHub artifact. Run with a fresh output
directory for each revision, retaining the private cache root.

A shared segment cache entry is identified by scene/frame dimensions,
absolute frame interval, exact serialized scene state, renderer/art/config
dependency digest and runtime metadata. The cache is visual only. Every
entry is validated before use, not treated as an approval. Timing changes
may invalidate downstream scenes; changed assets or engine invalidate all
affected dependencies. Failed or unknown validation should result in a new
render or an explicit failure, not a guessed hit.

The audio mix is rebuilt to match the new full timeline from approved WAVs.
The strict renderer's existing audio preflight still runs. This wrapper
also independently checks complete source-scene marks, final duration,
both A/V tracks and full decode. A `candidate-receipt.json` says
`production_qa_required:true` and `publication_allowed:false`; it is NOT a
release receipt.

Before any later production integration, the unchanged producer must still
do its script/voice/ASR, exact run/prop, SATPAM, duration/loudness, dead-air,
visual reviewer, producer vision and final human-outro checks. The candidate
does not substitute for these gates. For an engine/asset/timing/dependency
change or invalid cache, rebuild what is affected (fall back to full if unsure).
Always run whole assembled output QA. The offline wrapper performs no
queue, publication, state commits, upload or dispatch.

## Tests

```sh
SCENE_CACHE_MODULE=/private/shared-engine-review NICOL_PINNED_RENDERER=/private/pinned/drama_yt.py python -m unittest discover -s tests -p test_selective_review.py -v
```

Uses true x264 render/concat, a tiny synthetic A/V fixture, and exercises
negative checks. In local tests using the shared candidate module:
first run 2 misses; change one scene 1 hit + 1 miss; modify renderer inputs
2 misses; final mux and full A/V decode valid. Eight tests passed, including exact pinned render() port and error-on-wrong-digest test.
No full currently unpublished Nicol episode, ASR/vision service, live Actions
or exact combined pin overlay has been tested here.

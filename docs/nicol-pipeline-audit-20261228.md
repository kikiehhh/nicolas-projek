# Nicol pipeline audit, 28 Dec 2026 WITA

Scope: regular production orchestration and its existing pinned engine (`69c3de35b2d7cdec82041a10e61d756e109471f0`). No storyline, voices, assets, thresholds, upload settings, release ledger, or main branch changed by this audit. Do not dispatch the ordinary workflow from this review branch.

## Evidence

- Regular run 52264451436 finished green with `task=none` (all actual production/publish jobs skipped). Plan nevertheless checked out the entire engine and overlaid/compiled it, consuming about 16s of a 36s paused run. Plan uses only local config and request JSON.
- Historical full ep08 run 51705303214: all 68 audio lines came from bank/cache; its mandatory producer voice review consumed about 30m37s (01:59:20 to 02:29:57); 9 batch model requests were observed with quota/model retries. Actual 6528-frame 272s render consumed about 7m13s (02:29:58 to 02:37:10 UTC). It was later held by the vision reviewer. A successful workflow is not necessarily an accepted episode.
- Producer's original cache path was fresh on every runner, and its key used only a shortened audio SHA1 plus emotion; it did not bind character, exact expected text, acting direction, or judge contract.
- The render condition allowed `mode=rerender` even if the plan task was none (paused request push) or publish-only, or if plan had failed. Deterministically held/deferred voice-stage statuses also triggered redundant immediate render setup.
- `save_state.sh` previously could ignore git add/commit failures and push an unchanged head, reporting a false state-save success.

## Review patch

- Plan no longer overlays an engine it never uses. Scope the render job to successful production plans; require explicit full episode for rerender; reject invalid modes and ordinary manual production while disabled (private review must use a separately validated, genuinely review-only route). Review branch ordinary workflows cannot check out and write main. Do not launch render after the preflight/voice job held or deferred; a real correction or quota recovery must decide the retry. Retain eligible voiced and backlog-full paths.
- Restore/save producer verdict cache across runs. SHA-256 binds WAV bytes, character ID/name, exact text, emotion, full direction, producer version, prompt and thresholds. A changed input receives a fresh verdict; valid cached judgments still go through unchanged coverage and acceptance rules. Old weak keys cannot be reused. Store only naturalness and three boolean flags in the cache, never text, notes, secrets, or WAVs. Missing, duplicated, malformed and unavailable judgments are never cached. Cache I/O failure falls back to live judging (no QA bypass).
- State save fails loudly on git add/commit error; existing bounded rebase retries preserved.

## Validation

16 offline regressions passed against the pinned producer source and actual Plan/State shell, with mocked model only. Tests check cache misses for every dimension, malformed/duplicate/missing model output, partial retry, I/O failure, explicit no-cache, old cache rejection, workflow scope and invalid inputs, paused schedule/push, and state commit failure. Commands after overlay:

```
python -B nicol_tools/test_producer_judge_cache.py drama_producer.py
python -B nicol_tools/test_pipeline_hardening.py
```

Workflow syntax, Bash syntax, and patched Python compilation passed. Live GitHub cache timing, full renderer integration and current full film QA remain untested; do not promise the entire 30m saving. Local ASR/prosody and visual gates still run and changed/new clips are judged by the live service.

## Remaining production work

The current ep08 draft is held and still unaligned to the revised shared Bayu timeline. Its state/meta are not proof of a current accepted film. Wait for actual accepted Bayu continuity, align exact scene/direction and verify the current script and voice. The ordinary pinned producer exits when config.enabled=false; its repair path can queue a release. The existing encrypted review workflow has a different, older engine pin and overlapping source patches. Test compatibility and enforce a private review-only path (no release queue, no publishing), not a blind engine pin swap or gate bypass. Maintain the existing pause until that safe path and current script are verified. Satpam currently defaults to a moving Bayu main ref; coordinate with the Bayu guard audit before pin change, and prevent persistent deterministic holds from being rerendered unchanged. Review-only media must stay private.

Main remains untouched.

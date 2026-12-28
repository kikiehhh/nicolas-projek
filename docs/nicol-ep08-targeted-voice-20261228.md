# Targeted Nicol ep08 voice cue (review only)

Current draft still has nine scenes and 68 dialogue lines and is held. This is not an alignment to the final Bayu cut and is not render authorization.

Latest verified production run 51970600245 (Dec 26 UTC), render job 160685144167: 43-frame deterministic visual preflight passed; producer judgments covered 68/68. Two initial voice failures, three retakes in two rounds, one remaining failure. Render stopped before video generation and did not queue a replacement.

The sole remaining failed line is zero-based `s2l7`, Nicol: `Enggak. Kamu di belakang kami aja, ya.`. Its speech-text check passed but judged delivery was too flat for its worried emotion. The source text and cue were identical at the prior run head and current main. The old direction requested relaxed delivery, inconsistent with the scene's worry/protectiveness.

This patch preserves exact text, voice identity, worried emotion, gesture, positions, world, and all other dialogue. The replacement cue is under the producer's 80-character direction envelope and avoids switching voice-lock register to whisper. `producer_retake_ids` targets only this one existing line if its new full QA still fails. Do not bypass fresh judgment or ASR; it must use Nicol's locked trained voice designation and matching register. Other verified audio takes are unaffected. If the final canon draft moves or rewrites this line, recompute/remove the positional retake ID and revalidate. A retake will be needed only if the existing take remains unsuitable; no regeneration has been executed yet.

The older vision hold from run 51705303214 (wrong/no observed action in scene 3) must also be reevaluated with exact fresh marks and final V9 continuity; this single voice cue does not resolve that separate uncertainty. Keep production/upload disabled.

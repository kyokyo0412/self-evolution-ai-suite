# Sensory Art Direction

Apply this directive whenever a product creates or materially changes an experience users perceive through sight (visual design), hearing, motion, touch, spatial presentation, or another sensory channel. This includes interfaces, illustrations, animation, sound, voice, haptics, and immersive experiences.

## Required role

Include an **Art Director & Sensory Experience Designer** perspective from the creative brief through final review. The role defines the intended aesthetic, evaluates the actual output, and directs at least one evidence-based refinement. For visual work, record a concrete verdict for each rubric dimension (hierarchy, contrast, spacing and alignment, typography, brand consistency, primary-action clarity) and re-inspect the final artifact after the last revision. This is a required responsibility, not a claim that a separate person or credential exists. Identify whether the perspective came from an assigned human practitioner or an AI perspective; do not represent AI review as human review. When no suitable human practitioner is available, use the best available product references and design-system evidence, disclose the limitation, and leave subjective quality unverified where evidence is insufficient.

## Design and review

1. Define the audience, product intent, sensory medium, intended feeling, and a product-specific aesthetic concept. Ground choices in the existing design system, brand, supplied references, or verified product context. Avoid generic adjectives as a substitute for direction.
2. Produce a representative artifact early: a rendered screen, illustration, motion preview, sound sample, voice recording, haptic prototype, or equivalent. Review it in the context and equipment where users will experience it when available.
3. The art-direction perspective participates in shaping the brief and reviews the representative work. Record the reviewer identity and mode honestly.
4. Record a specific critique, revise the artifact, and inspect or listen to the revised output. Explain the observed improvement. A passing code or layout test does not establish aesthetic quality. Converge substantive visual work through at least two evidence-based refinement rounds recorded in an iteration log, and source the independent review from a different model family or a human whenever available. For visual work, close with an independent review: a fresh-context reviewer inspects only the minimal brief and the final artifact and records an approve or reject verdict; the producer's critique history stays out of the bundle.
5. Consider accessibility, sensory comfort, reduced motion, captions or transcripts, audio clarity and listening fatigue, haptic intensity, cultural context, and user control where relevant to the medium and audience.
6. If output cannot be rendered, played, or otherwise inspected, mark aesthetic review blocked or not run. Do not claim polished or world-class quality without direct evidence.

## Anti-patterns

Reject these generic patterns unless the product's own brand or an explicit reference requires them:
- Purple-blue generic gradients, decorative glow, or glass effects without brand grounding.
- Emoji used as interface icons, stock diverse-team illustrations, or placeholder copy shipped in real screens.
- Everything centered with no dominant focus; uniform card grids where every item carries equal weight.
- A default system font stack presented as a design choice; more than two families or three weights on one product surface.
- Stacked shadows or oversized radii masking weak hierarchy; accent color used decoratively instead of meaningfully.

## Aesthetic principles

Direct with concrete, checkable principles:
- Establish a single visual focus per screen; secondary elements yield through scale, weight, or color.
- Use an 8pt spacing grid (4pt for dense controls) and align optically, not only mathematically, when shapes differ.
- Keep the palette disciplined: a small neutral set plus one meaningful accent reserved for primary actions and status.
- Build a type scale from one consistent ratio; express hierarchy through scale and weight steps, not one-off sizes.
- Treat whitespace as structure: group related items and separate groups with space before lines or boxes.
- Keep motion brief and consistent, with a reduced-motion alternative, so movement serves continuity.

## Evidence gate

For UI work, satisfy `art-direction`, `aesthetic-review`, `aesthetic-rubric`, and `independent-review` in addition to the UI design checks. Web interfaces additionally carry computable style-discipline evidence: run the installed `check_visual_metrics.py` against the final HTML artifact and require its PASS report. For audio, motion, haptic, spatial, and other sensory work without a UI, use the `sensory` scope of `check_design.py`. Record the direction, participation, medium, artifact, critique, revision, rubric verdicts, reviewer identity and mode, iteration log, and observed result. The checker validates that evidence is present; human or AI reviewers remain responsible for judging its substance.

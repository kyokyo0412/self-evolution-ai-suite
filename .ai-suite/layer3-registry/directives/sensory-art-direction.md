# Sensory Art Direction

Apply this directive whenever a product creates or materially changes an experience users perceive through sight (visual design), hearing, motion, touch, spatial presentation, or another sensory channel. This includes interfaces, illustrations, animation, sound, voice, haptics, and immersive experiences.

## Required role

Include an **Art Director & Sensory Experience Designer** perspective from the creative brief through final review. The role defines the intended aesthetic, evaluates the actual output, and directs at least one evidence-based refinement. This is a required responsibility, not a claim that a separate person or credential exists. Identify whether the perspective came from an assigned human practitioner or an AI perspective; do not represent AI review as human review. When no suitable human practitioner is available, use the best available product references and design-system evidence, disclose the limitation, and leave subjective quality unverified where evidence is insufficient.

## Design and review

1. Define the audience, product intent, sensory medium, intended feeling, and a product-specific aesthetic concept. Ground choices in the existing design system, brand, supplied references, or verified product context. Avoid generic adjectives as a substitute for direction.
2. Compare two feasible directions on one representative moment before building out the product. A sketch, storyboard, or rough sound cue is enough for each direction. Keep the content or scene fixed. Name what the user should notice, feel, or understand, then choose the direction whose concrete choices best support that outcome. For a maintenance change, keep both options within the existing product language.
3. The art-direction perspective participates in shaping the brief and reviews the representative artifact. Record the reviewer identity and mode honestly.
4. Inspect the running or playable output for each changed medium in a representative context. Capture the same content, action or time range before and after the revision. Record a specific weakness, the decision it prompted, and the observed change. If one changed medium cannot be inspected, leave the combined review open. A passing code or layout test does not establish aesthetic quality.
5. Consider accessibility, sensory comfort, reduced motion, captions or transcripts, audio clarity and listening fatigue, haptic intensity, cultural context, and user control where relevant to the medium and audience.
6. If output cannot be rendered, played, or otherwise inspected, mark aesthetic review blocked or not run.

## Negative Constraints

- [X] Do not claim polished or world-class quality without direct evidence.
- [X] Do not accept a passive animation as proof that user controls work. Exercise each required interaction and verify its effect.

## Evidence gate

Keep art review inside the design step. Return to the caller for engineering, tests and delivery. For interactive scenes including direct manipulation without widgets, preserve `scene_plan.json` beside the review and include `--scope interactive` alongside UI or sensory checks.

For substantial visual work, apply TDD Team's recursive scene design protocol. Review the whole composition before authorizing the next layer of a focal branch. For sound, listen to the rough mix before detailing individual cues and verify the revised cue in the whole mix.

For UI work, satisfy both `art-direction` and `aesthetic-review` in addition to the UI design checks. For audio, motion, haptic, spatial, and other sensory work without a UI, use the `sensory` scope of `check_design.py`. Use the medium-specific review in TDD Team's design review reference. Record the chosen and alternative directions, the reason for the choice, distinct before and revised captures, and the review context. The checker validates the submitted record. Reviewers remain responsible for the quality and accuracy of its observations.

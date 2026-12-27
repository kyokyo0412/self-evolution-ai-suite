# Recursive scene design
**Document Revision:** 16

Core: a believable environment of real, recognizable objects, each decomposed into meaningful parts and distributed with intent; repetition varies kind and form, never only tint or position; design stays plan-only and cheap.

RSD produces an art plan only: design intent for the caller, not implementation. The caller owns rendering, controls, physics, accessibility, tests and delivery, and keeps `scene_plan.json` separate. A region may be a mass of light, a crowd or a rhythm of silhouettes; it need not match a class, mesh or draw call. Design is plan-only: judge the described composition; captures belong to the caller. A review record cannot prove controls work; after the final pass, resume the caller's engineering task.

## Core rules

### Scene - once per scene, one clause each

1. Ladder: what scene is this, what does it truly hold, what plausible addition would enrich it, and how do the groups distribute?
2. A scene is an environment, not a solitary object: derive its believable supporting cast from the setting and place each item where it would really stand, with a role in the composition. Choose unspecified categories yourself from the setting, period, use and mood; when locked counts cannot express that cast, propose the smallest category increase instead of flattening diversity into color tints.
3. Preserve every brief constraint - subject, setting, dimensions, motifs, exclusions, counts, complexity - separate user constraints from artistic choices, record world scale when relevant, and disclose any canvas you choose.
4. Compare two visual treatments in one or two sentences each; select by the emotion and first read they give; do not produce two full plans or two renders. Name viewpoint, silhouette, value masses, negative space, light, palette and the eye path; for motion, key poses and rhythm.
5. Establish the whole before its parts: foreground, middle distance and background by purpose; activity areas, quiet intervals and evidence of life. Distribute repeated motifs as clusters and patches with bare ground and quiet bands, attenuated near the focus, gathered where they belong. Keep the focus legible at thumbnail scale; Question a default symmetric layout unless symmetry serves the concept.

### Objects - once per object or family, one clause each, inside the plan rows

6. Break each mass into its characteristic structure: ground siblings in balance, continuation, contact, scale or contrast, connect adjacent groups in the intent, and keep overlaps and perspective telling the same story.
7. Name every object as the real-world thing it is and decompose it into its characteristic real parts - a bicycle becomes handlebar, frame, wheels, pedals, saddle, rear rack and stays. Each part contributes to the owner's function or identity, its intent states its shape, size and color, siblings relate through actual assembly and contact, and you state how the parts assemble into the whole. An unnamed geometric color block is not a designed object.
8. `form` says what makes it recognizable at delivery size: instant noodles read as a tub, biscuits as a thin box with a biscuit motif.
9. When many similar items share a frame, maximize their distinguishability: kinds and form factors within the family first, tint second - identical geometry differing only by color reads as a grid. Vary state, orientation, spacing clusters and lighting; position alone is not variation, and uniform scatter reads as a carpet. Keep natural distributions irregular in position, size and brightness, grouped by real structure; break regular arrangements with per-item height, grouping, gaps or tilt; standardized families vary state, distance scale and rhythm.
10. `arrangement` states how the group is placed - rows with breaks, drifts, clusters, scatter with quiet bands or constellation groupings - and where the pattern stops. Silence leaves it to the implementer, who defaults to regular rows.
11. Ambient elements - dust, bubbles, light points, mist, rain streaks - are atmosphere, not content: each needs a motivation naming volume and reason, a localized extent and a quiet weight. These never substitute for designed detail and never carpet the frame.

### Layers

12. At L3 and beyond, explain larger forms with material, construction, wear, reflected color and gesture; distant forms share depth through softer edges and quieter values.
13. Work breadth first. Before deepening, read the whole layer as a composition: which addition steals focus, which join feels weightless, which area looks generic? Correct the strongest weakness, preserve intentional quiet, and record the reading and its fix. Squint at any capture the caller provides; during plan-only work, judge the described masses, spacing and quiet from the plan itself. Quantity reached is not richness: counts and passing tests never establish that the frame reads well.
14. Scale ceremony to the frame: small compositions read every layer; large ones read at L1, after mid-level consolidation and at the final pass, with intermediate layers held by the written contract alone. A BLOCKED revision or needs_work finding triggers an immediate re-read. Stop at the requested level.

## Plan contract

Write `art_plan.jsonl` in reading order within each level; the first sibling anchors its group. Every row: stable `id`, `parent`, positive pixel `size`, `role`, `intent`. A `kind` row adds `form`. `quantity > 1` adds `variation` - names the dimensions it changes, kinds and form factors first - and `arrangement`; the intent says where the motif gathers and where it stays quiet. Each later sibling adds `peer` (an earlier sibling) and `relation`. `atomic: true` adds `why_atomic`; optional `children` fixes a local count. Count physical subjects once, with consistent singular names: a sleeve adds detail, not a second rider. A quantity records a brief-driven count, never a filler target; detail comes from deeper structure and real variation, never from stacking near-identical instances.

Use the requested depth (default four) and the requested exact child count per eligible parent, or `per_node`; default at least two meaningful parts or one declared focal insert with `children: 1`. Stop at the depth limit, at or below the threshold (default 8 pixels), or at an indivisible mark with a reason; never inflate sizes, invent filler or lower depth; report any unreachable-depth conflict and the achieved depth.

The caller records constraints once in `art_brief.json`; only `size` is required:

```json
{"size":[1600,900],"kinds":2,"objects":5,"max_depth":2,"children":2,"per_node":{"rider":3},"min_pixels":8}
```

Finish with one critique line: the weakest region, whether any area read as uniform, generic or grid-like, and what the revision changed; it accounts for every ambient layer by name and states what was localized, thinned or removed; confirms each repeat family kept its planned arrangement; and whether every named object reads as what it is.

Run `python3 "$skill_dir/scripts/check_scene_tree.py" art_plan.jsonl --art-brief art_brief.json` once per complete authoring pass, not per row; author a full level in one pass and fix all reported reasons in one revision. It reads the written contract only, reports rows and objects so bloat is visible, and needs no level totals. Explicitly distinct parts still need individual decisions; if resources run out, report incomplete coverage and preserve the plan.

```jsonl
{"id":"street","parent":null,"size":[1600,900],"role":"Dusk commute","intent":"A lone rider leaves the warm market for blue rain","focus":"Amber cap","palette":"Slate blue and amber","light":"Low warm light from left","composition":"A diagonal road opens into quiet sky at right"}
{"id":"rider","parent":"street","size":[410,520],"role":"Moving silhouette","intent":"Forward lean echoes the road","kind":"cyclist","quantity":1,"form":"Hunched rider with an amber cap"}
{"id":"lamps","parent":"street","size":[8,140],"role":"Distance markers","intent":"Broken amber rhythm","kind":"lamp","quantity":4,"variation":"Dim and shorten toward the bend; gather at the crossing, thin into the quiet sky","arrangement":"Follow the bend in a loose line, thinning toward the quiet sky","form":"Tapered pole with a warm glass lantern","peer":"rider","relation":"Lead the eye back to the cap"}
{"id":"cap","parent":"rider","size":[65,38],"role":"Focal accent","intent":"Sharp amber crescent against blue"}
{"id":"coat","parent":"rider","size":[170,210],"role":"Gesture","intent":"Wet slate folds trail left","peer":"cap","relation":"Repeat the crescent at lower contrast"}
{"id":"cycle","parent":"rider","size":[400,230],"role":"Ground contact","intent":"Two dark arcs at road level","peer":"coat","relation":"Counter the coat diagonal with a stable wheelbase"}
{"critique":"The lamps rivaled the cap","revision":"Dimmed distant lamps and reserved sharp edges for the cap","rationale":"The diagonal now ends at the rider"}
```

## Efficiency

Cost scales with written rows, not with item counts: a repeated family is one row, and individual rows are written only for explicitly distinct parts. Keep every field to one terse clause. The meaning ladder is answered once per object or family, inside the plan rows - never as separate essays, never per instance, and never by rendering.

## Handoff

The Art Director judges the plan and describes the intended visual result without claiming that it was rendered; return the plan and unresolved constraints to the caller. For a design-only request, finish here. For product work the caller builds the scene, compares actual captures against the plan at delivery size, and corrects visual drift - uniform scatter, unmotivated ambient fill, noise that steals the focus, and grids left by silence - by adjusting distribution, variation or motivation, then independently tests behavior and motion. Use the existing sensory review for sound and combined media; for audio, listen to the full mix before refining cues. Size and pixel information applies only to visuals.

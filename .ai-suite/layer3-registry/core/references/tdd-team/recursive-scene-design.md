# Recursive scene design
**Document Revision:** 10

RSD produces an art plan only. The Art Director owns the intended experience, composition, visual relationships and critique. The caller owns architecture, implementation, controls, rendering, physics, accessibility, tests and delivery. Keep `scene_plan.json` separate. A region may describe a mass of light, a crowd or a rhythm of silhouettes. It need not correspond to a class, mesh, component or draw call.

## Read the brief before composing

Preserve the subject, setting, dimensions, required motifs, exclusions, category counts, object counts and requested complexity. Choose unspecified categories and objects yourself from the setting, period, use and mood. Describe dimensions in delivery pixels. Record world scale separately when relevant. If dimensions are missing, choose a representative canvas and disclose it. Distinguish user constraints from artistic choices.

The caller records the constraints once in `art_brief.json`. This input is independent of the plan. Only `size` is required. For example:

```json
{"size":[1600,900],"kinds":2,"objects":5,"max_depth":2,"children":2,"per_node":{"rider":3},"min_pixels":8}
```

- Count physical subjects or props once in the inventory. `kinds` counts distinct categories and `objects` sums their quantities. Use consistent singular names. A rider's sleeve adds detail without adding a second rider. Use optional `"inventory":{"lamp":4}` to lock quantities for named categories. Leave all unspecified choices to the artist. Compare the resulting inventory with the original brief during art review.
- L0 is the whole. Use the requested depth, default four expansions. Use the requested exact number of direct children for each eligible parent. A named `per_node` count overrides the general count. When unspecified, choose at least two meaningful parts or explicitly plan a single focal insert with `children: 1`. More siblings describe more distinct aspects of one whole. More depth reveals finer structure within each aspect. Detail comes from deeper structure and real variation, never from stacking near-identical instances: a `quantity` records a brief-driven subject count, not a filler target. When a layer's only contribution is many copies of one motif, treat them as a shared motif with the variation and distribution rules below, or subdivide distinct aspects of the owner instead.
- Stop at the depth limit, when either displayed dimension is **at or below** the requested threshold (default 8 pixels), or at an indivisible mark with a specific reason. A small icon's visual threshold is independent of its interaction target. Never inflate sizes, invent filler or silently lower depth. If no path can reach the requested depth, report the conflict and the achieved depth to the caller.

## Compose from the whole to its parts

1. At L0 compare two visual treatments. Select one by the emotion and first read it gives the audience. Describe viewpoint, silhouette, value masses, negative space, light direction, palette and the path from focus to resting area. For motion, name the key poses and the visual rhythm.
2. At L1 establish the entire composition before refining any region. Allocate foreground, middle distance and background by visual purpose. A large scene needs distinct areas of activity, quiet intervals and evidence of life. Distribute repeated motifs as clusters and patches with bare ground and quiet bands between them; never scatter them uniformly across the frame. Attenuate density near the focus and along the path from focus to resting area, and gather motifs where they belong, such as curbs, shorelines and edges. Keep the focus legible at thumbnail scale.
3. At L2 break each mass into its characteristic structure. Explain what each part contributes to its owner. Ground sibling relationships in balance, continuation, contact, scale or contrast. Connect adjacent groups in the intent, such as a rider's foot meeting a pedal. Check that overlaps and perspective tell the same story.
4. At L3 and beyond use material, construction, wear, reflected color and gesture to explain the larger forms. A raincoat becomes panels, folded seams, beads catching the same rim light. Let distant forms share depth with the hero through softer edges and quieter values. For repeated motifs vary form and state (bud, open, seeded; new, worn; lit, unlit), orientation, spacing clusters and slope lighting while retaining family resemblance. Varying position alone is not variation: near-identical copies read as noise, and uniform scatter reads as a carpet.
5. Work breadth first. Before deepening, read the entire layer as a composition. Compare it with the parent idea. Which addition steals focus, which join feels weightless, which area looks generic? Correct the strongest weakness and preserve intentional quiet. Record each layer reading with the region that looked generic or uniform and the fix applied. Squint at the capture: a region reading as uniform noise or carpet is the strongest weakness; correct its distribution before deepening. Quantity reached is not richness: counts, draw calls and passing tests never establish that the frame reads well. Stop at the requested level even if this example goes deeper.

## Deliver one art plan

Write `art_plan.jsonl` in reading order within each level. Each line describes one design decision. Use stable IDs, positive displayed width and height, a role within the whole, and a concrete visual intent. The first sibling anchors its group. Each later sibling references an earlier sibling through `peer` and describes the relationship in natural language. Optional `children` fixes a local count within the brief. For atomic marks use `atomic: true` and `why_atomic`. Finish with the Art Director's critique, the revision actually incorporated and its rationale. The critique names the weakest region observed, whether any area read as uniform or generic, and what the revision changed.

```jsonl
{"id":"street","parent":null,"size":[1600,900],"role":"Dusk commute","intent":"A lone rider leaves the warm market for blue rain","focus":"Amber cap","palette":"Slate blue and amber","light":"Low warm light from left","composition":"A diagonal road opens into quiet sky at right"}
{"id":"rider","parent":"street","size":[410,520],"role":"Moving silhouette","intent":"Forward lean echoes the road","kind":"cyclist","quantity":1}
{"id":"lamps","parent":"street","size":[8,140],"role":"Distance markers","intent":"Broken amber rhythm","kind":"lamp","quantity":4,"variation":"Dim and shorten toward the bend; gather at the crossing, thin into the quiet sky","peer":"rider","relation":"Lead the eye back to the cap"}
{"id":"cap","parent":"rider","size":[65,38],"role":"Focal accent","intent":"Sharp amber crescent against blue"}
{"id":"coat","parent":"rider","size":[170,210],"role":"Gesture","intent":"Wet slate folds trail left","peer":"cap","relation":"Repeat the crescent at lower contrast"}
{"id":"cycle","parent":"rider","size":[400,230],"role":"Ground contact","intent":"Two dark arcs at road level","peer":"coat","relation":"Counter the coat diagonal with a stable wheelbase"}
{"critique":"The lamps rivaled the cap","revision":"Dimmed distant lamps and reserved sharp edges for the cap","rationale":"The diagonal now ends at the rider"}
```

Run `python3 "$skill_dir/scripts/check_scene_tree.py" art_plan.jsonl --art-brief art_brief.json`. This checks the written contract only. It reads one record at a time and uses a temporary disk index for ownership. No level totals, projected growth or all-pairs comparisons are needed. Use a shared motif with quantity and variation for repeated objects. The variation names the dimensions it changes - form, state, orientation, spacing clusters, lighting - and the intent says where the motif gathers and where it stays quiet. Explicitly distinct parts still need individual decisions. If resources run out, report incomplete coverage and preserve the plan.

The Art Director judges the plan. Describe the intended visual result without claiming that it was rendered. Return the plan and unresolved constraints to the caller. For a design-only request, finish here. For product work the caller builds the scene, compares actual captures against the plan at delivery size, corrects visual drift - including uniform scatter, unmotivated ambient fill and noise that steals the focus - by adjusting distribution, variation or motivation, and independently tests behavior and motion. Use the existing sensory review for sound and combined media.

# Recursive scene design
**Document Revision:** 11

RSD produces an art plan only. The Art Director owns the intended experience, composition, visual relationships and critique. The caller owns architecture, implementation, controls, rendering, physics, accessibility, tests and delivery. Keep `scene_plan.json` separate. A region may describe a mass of light, a crowd or a rhythm of silhouettes. It need not correspond to a class, mesh, component or draw call.

## Read the brief before composing

Preserve the subject, setting, dimensions, required motifs, exclusions, category counts, object counts and requested complexity. Choose unspecified categories and objects yourself from the setting, period, use and mood. Derive the scene's believable supporting cast from the setting and place each item where it would really stand; a subject without its environment reads as a cutout. Describe dimensions in delivery pixels. Record world scale separately when relevant. If dimensions are missing, choose a representative canvas and disclose it. Distinguish user constraints from artistic choices.

The caller records the constraints once in `art_brief.json`. This input is independent of the plan. Only `size` is required. For example:

```json
{"size":[1600,900],"kinds":2,"objects":5,"max_depth":2,"children":2,"per_node":{"rider":3},"min_pixels":8}
```

- Count physical subjects or props once in the inventory. `kinds` counts distinct categories and `objects` sums their quantities. Use consistent singular names. A rider's sleeve adds detail without adding a second rider. Use optional `"inventory":{"lamp":4}` to lock quantities for named categories. Leave all unspecified choices to the artist. Compare the resulting inventory with the original brief during art review.
- L0 is the whole. Use the requested depth, default four expansions. Use the requested exact number of direct children for each eligible parent. A named `per_node` count overrides the general count. When unspecified, choose at least two meaningful parts or explicitly plan a single focal insert with `children: 1`. More siblings describe more distinct aspects of one whole. More depth reveals finer structure within each aspect.
- Stop at the depth limit, when either displayed dimension is **at or below** the requested threshold (default 8 pixels), or at an indivisible mark with a specific reason. A small icon's visual threshold is independent of its interaction target. Never inflate sizes, invent filler or silently lower depth. If no path can reach the requested depth, report the conflict and the achieved depth to the caller.

## Make one scene, then refine it

1. **Whole.** Start with one observable moment: who is doing what, where, and what just happened? For an interface use the user's next decision. Reuse the caller's two treatments or compare two thumbnail ideas once. Choose a dominant silhouette and name its actual node in `focus_id`. At thumbnail size trace the eye from entry to focus to a quiet exit. Set one viewpoint, horizon, light source and value hierarchy.
2. **Masses.** Lay out the entire frame before deepening. Establish scale from a familiar object, ground weight through contact and reserve breathing room around the focus. A foreground overlap can frame the action. A bright background sign can steal it. Vary density and compress distant contrast.
3. **Parts.** For each child state in `purpose` how it completes its parent. A roof sheds rain, a gutter collects it, a puddle below catches the same light. Keep physical ownership distinct from visual influence. Give the gutter to the building and the puddle to the street. Describe their shared cause in the intent. A parent must still read as the intended whole when its parts are seen together.
4. **Relationships.** Anchor each sibling group with its first part. Connect each subsequent part to an earlier sibling using `peer` and a specific `relation`. Explain how alignment, gesture, occlusion, counterweight or reflected light changes the reading. Check scale, perspective and light across adjoining groups. Avoid merely stating that two objects coexist.
5. **Detail.** Refine breadth first within the requested limits. Derive detail from use, material and environment. Concentrate sharp edges and small highlights near the action. Repeat a motif with variation elsewhere. Vary repeated families by kind and form first, not tint; identical geometry differing only by color reads as a grid. For grouped repeats, state where they gather and where they stay quiet; unstated placement defaults to the implementer's grid. Particles, mist and light points are atmosphere: motivated, localized and quiet; they never substitute for designed detail. At each layer ask what would be lost if an element disappeared. Remove redundant decoration or replace it with a consequential detail. Group repeated objects with quantity and variation where allowed. Never pad the plan to make it look elaborate.

At the end critique the weakest relationship against the original moment. Revise the relevant decisions once and explain the visible effect. Preserve the inventory and intentional empty space. Record only the final plan. No intermediate checker runs or separate essays.

## Deliver one art plan

Write `art_plan.jsonl` in reading order within each level. Each line describes one design decision. Use stable IDs, positive displayed width and height, a role within the whole, and a concrete visual intent. Each sibling needs a distinct `intent`. Omit peer fields on the anchor. Group identical motifs instead of copying the same intent. State what makes each named item recognizable - instant noodles read as a tub - in its intent or purpose. Optional `children` fixes a local count within the brief. For atomic marks use `atomic: true` and `why_atomic`. Finish with the Art Director's critique, the revision actually incorporated and its rationale.

```jsonl
{"id":"street","focus_id":"rider","parent":null,"size":[1600,900],"role":"Dusk commute","intent":"A lone rider leaves the warm market for blue rain","focus":"Amber cap","palette":"Slate blue and amber","light":"Low warm light from left","composition":"A diagonal road opens into quiet sky at right"}
{"id":"rider","purpose":"Carry the departure into the open street","parent":"street","size":[410,520],"role":"Moving silhouette","intent":"Forward lean echoes the road","kind":"cyclist","quantity":1}
{"id":"lamps","purpose":"Show how far the rider has left the market behind","parent":"street","size":[8,140],"role":"Distance markers","intent":"Broken amber rhythm","kind":"lamp","quantity":4,"variation":"Dim and shorten toward the bend","peer":"rider","relation":"Lead the eye back to the cap"}
{"id":"cap","purpose":"Separate the head from the sky","parent":"rider","size":[65,38],"role":"Focal accent","intent":"Sharp amber crescent against blue"}
{"id":"coat","purpose":"Make the forward movement legible","parent":"rider","size":[170,210],"role":"Gesture","intent":"Wet slate folds trail left","peer":"cap","relation":"Repeat the crescent at lower contrast"}
{"id":"cycle","purpose":"Support the rider and establish road scale","parent":"rider","size":[400,230],"role":"Ground contact","intent":"Two dark arcs at road level","peer":"coat","relation":"Counter the coat diagonal with a stable wheelbase"}
{"critique":"The lamps rivaled the cap","revision":"Dimmed distant lamps and reserved sharp edges for the cap","rationale":"The diagonal now ends at the rider"}
```

Run `python3 "$skill_dir/scripts/check_scene_tree.py" art_plan.jsonl --art-brief art_brief.json`. This checks the written contract only. It reads one record at a time and indexes compact plans in memory and larger plans on temporary disk. No level totals, projected growth or all-pairs comparisons are needed. Use a shared motif with quantity and variation for repeated objects. Explicitly distinct parts still need individual decisions. If resources run out, report incomplete coverage and preserve the plan.

The Art Director judges the plan. Describe the intended visual result without claiming that it was rendered. Return the plan and unresolved constraints to the caller. For a design-only request, finish here. For product work the caller builds the scene, compares actual captures against the plan at delivery size, corrects visual drift, and independently tests behavior and motion. Use the existing sensory review for sound and combined media.

# Recursive scene design
**Document Revision:** 6

This is a Phase 2 art substep only. Keep the caller's acceptance checklist and control contracts. Tree ordering applies only to visual expansions. It never gates independent logic, tests or input wiring. Keep `scene_plan.json` unchanged. A checker PASS permits only the proposed art expansion. After the representative pass or a blocked render, resume the saved engineering task and return to the caller for implementation, integration, regression and handoff. A capture cannot prove that controls work.

Use this workflow for new or substantially redesigned screens, compositions, animations, and game scenes. Pick one representative moment before applying the direction across the product. Use the existing design review for small changes within an established composition. For work without a visual canvas, use the staged listening workflow below.

## Art product standard

An art product is accepted only when it satisfies all of these:
- **Composition:** a clear first read, a focal path, readable silhouettes, intentional negative space, and a coherent value structure.
- **Light and color:** a consistent light vector, value key, color temperature, palette, and material response across the whole frame.
- **Material and detail:** hero areas carry dense, visible, believable detail; supporting areas are quieter; no invisible filler or repeated identical props without variation.
- **Narrative and rhythm:** the scene communicates a place, moment, activity, or mood; major beats and clusters are legible at the delivery size.
- **Style coherence:** line language, edge treatment, rendering language, and detail density remain consistent with the art brief.
- **Delivery:** readable and operable at the smallest supported viewport; within the stated performance budget.

Beauty is not pixel-verifiable by the checker. The checker validates contracts, declarations, and evidence. A human or vision review remains responsible for final aesthetic acceptance.

## Set the target from the brief

Copy the requested recursion count N into the existing acceptance checklist and set `max_depth` to N before L0. The root is L0, so four expansions reach L4. Honor explicit level ranges and inclusive counts. Use N = 4 only when unspecified. Pass the checklist value independently to every check. Never derive it from the generated tree or lower it to fit a partial result.

Before L0, create `art_brief.json` with:
- `intended_first_read`
- `focal_path` as an ordered list of node roles or regions
- `mood` and `narrative_moment`
- `references` as short style keywords, not external files
- `scale_intent` such as `micro_object`, `room`, `street`, `settlement`, `landscape`
- `smallest_viewport`
- `performance_budget`
- `value_key` such as `high_key`, `low_key`, `contrast_hero_supporting`
- `color_temperature` such as `warm_interior_cool_exterior`
- `material_language`
- `line_language`
- `detail_density_budget` as a small object with `hero`, `supporting`, `background`

Set `global_style` from the art direction. It contains:
- a nonzero three-component `light_vector` with components between -1 and 1
- a `palette` array of six-digit hex colors
- `value_key`
- `color_temperature`
- `material_language`
- `line_language`
- `detail_density_budget`
- `focal_priority`

Define what the light vector means for the project and keep the coordinate convention across the tree. A flat UI can use a neutral light direction as a reference for any shadows or illustrative accents.

## Workflow phases

1. **L0, intent and stage.** Choose the target viewport, camera, or frame and the intended first read. Capture the empty stage or coarse frame at the delivery size. Create the root with `planned_children` reserved for all major regions. Record the art brief and global style before any expansion.
2. **L1, breadth first.** In one `breadth_batch` proposal, list and expand all major regions as direct children of the root. Sketch using gray boxes, silhouettes, or wireframes. For a classroom scene, place the room, board, desk rows, and people at this stage. Render the whole frame. Inspect proportions, perspective, overlaps, clipping, value grouping, silhouette readability, and the focal hierarchy. For a UI, also inspect reading order and the primary action at the narrowest supported width. Record a review for each region using a capture that shows its context. L1 should normally contain 8–20 major regions or object clusters for a large, complex scene; do not collapse distinct areas into one vague wrapper.
3. **L2, batch breadth under each region.** For each L1 region, expand all of its planned immediate children in one `breadth_batch` proposal. Finish hero regions before supporting regions. Render each batch and inspect it in the whole composition as well as at the crop. L2 is where a region becomes visibly populated: desks, shelves, fixtures, furniture groups, props, signs, lighting elements, and circulation paths should appear as distinct children.
4. **L3 and deeper, priority depth first.** Choose one eligible parent at a time and expand all of its planned immediate children in one `breadth_batch` proposal. Finish eligible hero branches before expanding supporting branches. Inspect the result in the whole scene as well as at the crop. Supporting elements can reach the same depth. Give them quieter contrast and simpler silhouettes. Check material seams, contact shadows, wear, edges and small functional parts where visible. Vary repeated elements with purpose.
5. **Polish pass, allowed after structural approval.** A `polish_pass` proposal may adjust only `style`, material tags, light response, edge treatment, color relationships, contact shadows, and micro-contrast for approved nodes. It may not add, remove, reparent, or resize structural nodes. It requires a before/after capture and an `art_review` entry. Use polish passes to make hero areas sing without increasing structural density.
6. **Inherit style and constraints.** Read the root light vector and palette before proposing each node. Copy them into its `style` record and apply them to the output. If the classroom window is on the left, keep highlights and cast shadows consistent with that light as you refine faces, clothing, and furniture. A style or framing change needs a fresh review of the affected composition before further expansion. Child constraints may only tighten the parent's constraints.
7. **Stop.** Stop when either final displayed dimension is below 24 pixels, the node reaches its depth cap, or the node is an atomic visual element. Exactly 24 × 24 can still be subdivided if the other conditions permit. Use the actual display size, including the smallest target viewport when the same composition must work there. Keep necessary labels, cues, and hit areas legible and operable when simplifying fine detail. Stop also when the next expansion would add detail that is not visible or functionally meaningful at the delivery size.

## Plan breadth before detail

For every non-atomic node, record `planned_children` as a list of distinct immediate child IDs when creating the node. Reserve space before rendering. Name roles only until parent approval. The checker enforces declared IDs when the parent expands.

A parent may not have more `planned_children` than its `constraints.max_children`. If a region needs more immediate children than that limit, create intermediate cluster children first; do not split one parent expansion into multiple `breadth_batch` proposals. A parent is expanded exactly once, and a `breadth_batch` proposal must expand exactly all of that parent's `planned_children` IDs, no more and no fewer.

For a large scene:
- L0 root `planned_children` should reserve all major regions or object clusters.
- Each L1 region `planned_children` should reserve its distinct immediate content groups.
- L2 nodes should reserve desks, chairs, bags, work materials, shelves, fixtures, props, and other visible sub-elements.
- Group repeated instances by shared design and inspect variations in context.
- Avoid filler, duplicate wrappers, and invisible subdivisions. Every planned child must name a visible or functionally meaningful element.

Review each region for missing structures, activity, depth cues and relationships. Correct omissions before drilling down. Keep intentional negative space and clear sight lines. For a shallow request, include visible detail in the permitted layers.

## Scale, density, and variation grammar

Use three semantic scales:
- `macro`: world, district, street, room, stage, or major region.
- `meso`: furniture group, fixture cluster, vehicle, large prop, major silhouette.
- `micro`: drawer, handle, label, screw, seam, button, tile, leaf, cable, trim.

Every node declares `semantic_scale` as one of `macro`, `meso`, `micro`. A `micro` node must be `atomic` or have only atomic children. A `macro` node should not directly contain `micro` children unless they are the only visible content of that region.

Density must follow the art brief:
- Hero areas may use the `hero` density budget.
- Supporting areas use the `supporting` budget and quieter contrast.
- Background areas use the `background` budget and simpler silhouettes.
- Do not give supporting and background areas the same detail density as the hero.

Repeated elements must declare `variation_from_sibling` with a visible or functional difference: rotation, color from palette, scale, open/closed state, attachment, wear, label, content, or count. Identical repeated props without variation are a checker warning and an art review failure for hero areas.

## Node schema and inheritance

Use a reviewed `scene_tree.json` with a flat `nodes` object keyed by stable IDs. The single root has `parent: null` and `priority: "hero"`. Other nodes name their parent and use `hero` or `supporting`. A branch inherits supporting priority once marked supporting. Within a priority, the checker visits siblings by ID, so choose stable IDs in the desired order.

Each node records:

```json
{
  "parent": "root",
  "role": "desk_group",
  "priority": "hero",
  "semantic_scale": "meso",
  "position": [120, 240],
  "size": [320, 180],
  "atomic": false,
  "style": {
    "light_vector": [0.3, -0.5, 0.8],
    "palette": ["#1b2a41", "#324a5f", "#ccc9dc", "#f2e9e4", "#c9ada7", "#9a8c98"],
    "value_key": "contrast_hero_supporting",
    "color_temperature": "warm_interior_cool_exterior",
    "material_language": "worn wood, painted metal, soft fabric",
    "line_language": "clean silhouette, restrained edge"
  },
  "constraints": {
    "max_children": 12,
    "min_child_size": 24,
    "forbidden_materials": [],
    "spatial_relation": "inside",
    "detail_budget": 0.6
  },
  "detail_contributed": {
    "new_structures": ["desk row", "chair backs"],
    "new_materials": ["worn wood", "painted metal"],
    "new_micro_elements": ["screws", "drawer pulls", "seat seams"]
  },
  "planned_children": ["desk_1", "desk_2", "chair_1", "chair_2"],
  "variation_from_sibling": null,
  "art_intent": "hero desk cluster carries the classroom's lived-in feeling",
  "review": "captures/l2_desk_group_01.png"
}
```

Rules:
- `position` is the box origin `[x, y]` in canvas pixels. `size` is positive integer width and height at delivery size.
- `style` must be an exact copy of `global_style` at the time the node is created, plus any node-local material or line notes that do not contradict the global style.
- `constraints` governs how this node may be expanded. A child inherits the parent's constraints and may only tighten them: `max_children` may be lower or equal, `min_child_size` may be higher or equal, `forbidden_materials` must include all parent-forbidden materials, and `detail_budget` must be lower or equal. `spatial_relation` must be one of `inside`, `on_top_of`, `adjacent_to`, `attached_to`, `background`, or `foreground`.
- `detail_contributed` is mandatory for every non-root node and must contain at least one new item in one of its three arrays. An item is new only if the same string is not already present in the same array of the parent or any ancestor's `detail_contributed`. Do not use `detail_contributed` for renaming, regrouping, or repeating existing detail. Each new micro element must be visible or functionally meaningful at the delivery size.
- `planned_children` must be empty for atomic nodes. A non-atomic node must have at least one planned child unless it is at the depth cap or the final check has accepted it as a leaf with a recorded reason. The recorded reason is the node's `leaf_reason` field: a nonempty string explaining why the leaf stays unexpanded.
- If a parent has multiple children with the same `role`, each such child must set a non-empty `variation_from_sibling` string and those strings must be distinct among siblings.
- `art_intent` states what this node contributes to the first read, focal path, mood, or narrative. It is required for hero nodes and recommended for supporting nodes.
- `review` is added only after inspecting a render. Its value is a relative path to a nonempty capture beneath the reviewed tree's directory. Use the whole composition capture for each L1 region it covers. Use stable capture filenames for successive passes so the earlier observation remains reviewable.

`max_depth` defaults to 4 with the root at depth 0.

## Proposal schema and breadth_batch contract

Create a separate `proposal.json` before each design-modifying tool call. A `breadth_batch` proposal expands exactly one approved parent and exactly all of its `planned_children`:

```json
{
  "proposal_type": "breadth_batch",
  "parent_id": "desk_group_1",
  "children": [
    {
      "id": "desk_1",
      "parent": "desk_group_1",
      "role": "desk",
      "priority": "hero",
      "semantic_scale": "meso",
      "position": [130, 250],
      "size": [90, 50],
      "atomic": false,
      "style": { "light_vector": [0.3, -0.5, 0.8], "palette": ["#1b2a41", "#324a5f", "#ccc9dc", "#f2e9e4", "#c9ada7", "#9a8c98"], "value_key": "contrast_hero_supporting", "color_temperature": "warm_interior_cool_exterior", "material_language": "worn wood, painted metal, soft fabric", "line_language": "clean silhouette, restrained edge" },
      "constraints": { "max_children": 8, "min_child_size": 24, "forbidden_materials": [], "spatial_relation": "inside", "detail_budget": 0.4 },
      "detail_contributed": { "new_structures": ["drawer unit"], "new_materials": ["laminated wood"], "new_micro_elements": ["lock", "label holder"] },
      "planned_children": [],
      "variation_from_sibling": null,
      "art_intent": "hero desk carries the main work surface"
    }
  ]
}
```

Contract:
- `proposal_type` must be `"breadth_batch"` or `"polish_pass"`.
- Exactly one `parent_id` per proposal. The parent must already be approved and present in `scene_tree.json`.
- For `breadth_batch`, the `children` IDs must exactly match the parent's `planned_children` list. No missing IDs, no extra IDs, no duplicates.
- For `polish_pass`, no structural children are allowed. The proposal lists `node_id`, `style_patch`, `material_patch`, `light_patch`, or `edge_patch`, and must include before and after capture paths.
- The parent is expanded once. If a proposal is blocked, do not apply it; fix the cause and recheck the same parent.
- At L1 the parent is the root. At L2 the parent is an L1 region. At L3 and deeper, choose the next eligible parent by priority depth first: finish eligible hero branches before supporting branches.
- A `breadth_batch` is not permission to skip depth-first ordering. It only batches the immediate children of the one chosen parent.

## Art review

Create `art_review.json` after inspecting a capture. It records:
- `capture`
- `node_id` or `"whole_frame"`
- `first_read`: what the viewer notices first
- `focal_path`: the ordered path the eye takes
- `value_structure`: where the dark, mid, and light groups sit
- `color_and_light`: palette, temperature, light consistency
- `material_and_detail`: hero detail, supporting quietness, variation
- `narrative_and_mood`: what the scene communicates
- `issues`: concrete problems with node IDs or capture regions
- `scores`: each of `composition`, `value_color`, `light_material`, `narrative`, `detail_hierarchy`, `style_coherence` scored 0, 1, or 2
- `next_action`: `continue`, `polish`, `blocked`, or `final`

A hero node or whole-frame review with any score below 1 blocks final acceptance. A score of 2 requires evidence in the capture and a short justification. Do not use art review to weaken structural checker results.

## Checker contract and heuristics

Run:

```sh
python3 "$skill_dir/scripts/check_scene_tree.py" scene_tree.json proposal.json --depth "$N"
```

On success, apply only the approved expansion or polish, render it, inspect the result, and save the resulting reviewed state before proposing another expansion. A blocked result keeps the prior state active. Fix the cause and recheck. Keep render, inspection, and evidence collection separate from the next expansion.

The checker validates records and local capture references. It cannot inspect perspective, composition, pixels in the capture, or intercept tools. In addition to structural validation, the checker must enforce or warn on:

- **Planned-child integrity.** `planned_children` IDs are distinct, match the parent's `constraints.max_children`, and a `breadth_batch` expands exactly the declared IDs.
- **Size and atomicity.** `size` values are positive integers. A non-atomic node must have both dimensions at least 24 pixels. A node with either dimension below 24 pixels must be `atomic: true` and have an empty `planned_children`.
- **Constraint tightening.** Child `constraints.max_children <= parent.constraints.max_children`, `min_child_size >= parent.min_child_size`, `forbidden_materials` is a superset of the parent's list, and `detail_budget <= parent.detail_budget`.
- **Detail contribution.** Every non-root child has at least one non-empty `detail_contributed` item that is not duplicated from the same bucket of any ancestor. New micro elements must be visible or functionally meaningful at delivery size.
- **Repeated-role variation.** Siblings sharing a `role` have distinct non-empty `variation_from_sibling` values.
- **Semantic scale.** A `micro` node is atomic or has only atomic children. A `macro` node does not directly contain `micro` children unless they are the only visible content of that region.
- **Density budget.** The sum of child `detail_budget` values must not exceed the parent's `detail_budget`. Hero density must be greater than supporting density when both are present in the same region; background density must be the lowest.
- **Proportion and overlap warnings.** Warn when the sum of immediate child areas exceeds 1.25 × parent area, when child boxes extend more than 10% outside the parent box, or when child density exceeds the configured heuristic for the parent area. The density heuristic is the optional tree-level `child_density_max` (children per 10,000 square pixels of parent area); tree-level `strict_warnings: true` turns any warning into a blocking error. These are warnings unless the project explicitly configures them as errors.
- **Art review evidence.** Error when a hero node or whole-frame review is missing at final; warn when supporting nodes lack review. Error when a hero or whole-frame review has a score below 1. Warn when a score of 2 lacks a justification.
- **Polish evidence.** A `polish_pass` without before and after captures is an error. A polish pass that changes structure is an error.

## Final check

After the last render run:

```sh
python3 "$skill_dir/scripts/check_scene_tree.py" scene_tree.json --final --depth "$N"
```

Require a path to LN, no expandable leaves, a review capture for every node, and an `art_review.json` for every hero node and the whole frame. Require no hero or whole-frame rubric score below 1. If all branches end early, revisit framing or grouping where justified. If the target remains infeasible, report the achieved depth and the constraint. Keep art acceptance open and resume independent engineering work.

## Apply the same ordering to motion and sound

- **Animation:** Graybox the whole storyboard and set the camera and timing. Play an animatic before refining poses, easing, or effects. Refine the beat that communicates the action first, then replay the whole sequence at normal speed with interruptions or reduced motion as applicable. Use the same breadth-before-detail rule: reserve all major beats and moving elements before refining one beat; batch a parent beat's immediate sub-beats when they share timing and context. Use polish passes for easing, secondary motion, and effects only after the beat structure is approved.
- **Sound:** Sketch the whole cue map with silence, speech, ambience, music, and interface or game feedback. Listen to a rough mix in context before adding layers. Refine the cue the user needs most, one layer per pass, while keeping timing, space, and tonal character consistent with the mix. Stop adding layers when a cue is clear at the expected playback level, sits below audibility, or carries no distinct information. The visual pixel threshold applies to visual nodes. Use art review to judge mask, density, and clutter in the mix.
- **Combined media:** Replay the same event with visuals and sound together, then check its meaning with sound off and with motion reduced where supported. Record what the listener or viewer could perceive in each pass and what changed after refinement.

## Harness notes for low-context models (non-normative)

For models that struggle with multi-turn structured state, the harness may inject a compact state summary before each proposal: current depth, approved parent, its `planned_children`, last checker result, the next eligible parent by priority, the art brief's first read and focal path, and the current density budget. The harness may translate checker errors into one-sentence natural-language corrections. Do not weaken the contracts above; do not lower N; do not accept a partial tree as final. The model still owns the art decisions, `detail_contributed`, variation choices, polish passes, and review evidence.

# Recursive scene design
**Document Revision:** 4

This is a Phase 2 art substep only. Keep the caller’s acceptance checklist and control contracts. Tree ordering applies only to visual expansions. It never gates independent logic, tests or input wiring. Keep `scene_plan.json` unchanged. A checker PASS permits only the proposed art expansion. After the representative pass or a blocked render, resume the saved engineering task and return to the caller for implementation, integration, regression and handoff. A capture cannot prove that controls work.

Use this workflow for new or substantially redesigned screens, compositions, animations, and game scenes. Pick one representative moment before applying the direction across the product. Use the existing design review for small changes within an established composition. For work without a visual canvas, use the staged listening workflow below.

## Default composition pass

Render the whole graybox at delivery size. Check the focal silhouette, perspective, overlap, negative space and reading order. Fix the largest compositional weakness first. Refine the hero under the same palette and light direction. Keep supporting detail quiet. Compare the revised frame at the same size and resume engineering when the focal action reads clearly. No tree files or per-node commands are needed by default.

For a cycling pelican, check that the bill and wheel silhouettes separate, feet follow opposite crank positions and the body visibly transfers weight. Play a full revolution at normal speed to catch sliding or discontinuities. Verify viewer controls separately.

## Apply the same ordering to motion and sound

- **Animation:** Graybox the whole storyboard and set the camera and timing. Play an animatic before refining poses, easing, or effects. Refine the beat that communicates the action first, then replay the whole sequence at normal speed with interruptions or reduced motion as applicable.
- **Sound:** Sketch the whole cue map with silence, speech, ambience, music, and interface or game feedback. Listen to a rough mix in context before adding layers. Refine the cue the user needs most, one layer per pass, while keeping timing, space, and tonal character consistent with the mix. Stop adding layers when a cue is clear at the expected playback level, sits below audibility, or carries no distinct information. The visual pixel threshold applies to visual nodes.
- **Combined media:** Replay the same event with visuals and sound together, then check its meaning with sound off and with motion reduced where supported. Record what the listener or viewer could perceive in each pass and what changed after refinement.

## Optional structured tree

Only use the following file and per-call protocol when explicitly requested or required by the project.

### Lay out the whole frame before detailing a branch

1. **L0, intent and stage.** Choose the target viewport, camera, or frame and the intended first read. Capture the empty stage or coarse frame at the delivery size. Set `global_style` from the art direction. A flat UI can use a neutral light direction as a reference for any shadows or illustrative accents.
2. **L1, breadth first.** In a single proposal, list all major regions as direct children of the root. Sketch using gray boxes, silhouettes, or wireframes. For a classroom scene, place the room, board, desk rows, and people at this stage. Render the whole frame. Inspect proportions, perspective, overlaps, clipping, and the focal hierarchy. For a UI, also inspect reading order and the primary action at the narrowest supported width. Record a review for each region using a capture that shows its context.
3. **L2 and deeper, priority depth first.** Expand one eligible parent into immediate children per proposal and per design-modifying tool call. Approve the parent's render before writing the next layer. Finish eligible hero branches before expanding supporting branches. Inspect the result in the whole scene as well as at the crop. Keep supporting branches at L2 or shallower. At L3 a hero can carry meaningful detail. Set a higher limit deliberately, for example L4 for a visible facial detail in a close shot.
4. **Inherit style.** Read the root light vector and palette before proposing each node. Copy them into its `style` record and apply them to the output. If the classroom window is on the left, keep highlights and cast shadows consistent with that light as you refine faces, clothing, and furniture. A style or framing change needs a fresh review of the affected composition before further expansion.
5. **Stop.** Stop when either final displayed dimension is below 24 pixels, the node reaches its depth cap, or the node is an atomic visual element. Exactly 24 × 24 can still be subdivided if the other conditions permit. Use the actual display size, including the smallest target viewport when the same composition must work there. Keep necessary labels, cues, and hit areas legible and operable when simplifying fine detail.

### Check each proposal

Keep a reviewed `scene_tree.json` and create a separate proposal before each design tool call. Use a flat `nodes` object keyed by stable IDs. The single root has `parent: null` and `priority: "hero"`. Other nodes name their parent and use `hero` or `supporting`. A branch inherits supporting priority once marked supporting. Within a priority, the checker visits siblings by ID, so choose stable IDs in the desired order.

Each node records `position` as its box origin `[x, y]` in canvas pixels and `size` as its positive integer width and height at delivery size. It also records `atomic` as a boolean and `style` as a copy of `global_style`. The global style contains a nonzero three-component `light_vector` with components between -1 and 1, and a `palette` array of six-digit hex colors. Define what the light vector means for the project and keep the coordinate convention across the tree. `max_depth` defaults to 3 with the root at depth 0.

Add `review` only after inspecting a render. Its value is a relative path to a nonempty capture beneath the reviewed tree's directory. Use the whole composition capture for each L1 region it covers. Use stable capture filenames for successive passes so the earlier observation remains reviewable.

```sh
python3 "$skill_dir/scripts/check_scene_tree.py" scene_tree.json proposal.json
```

On success, apply only the approved expansion, render it, inspect the result, and save the resulting reviewed state before proposing another expansion. A blocked result keeps the prior state active. Fix the cause and recheck. Keep render, inspection, and evidence collection separate from the next expansion. The checker validates records and local capture references. It cannot inspect perspective, composition, pixels in the capture, or intercept tools.

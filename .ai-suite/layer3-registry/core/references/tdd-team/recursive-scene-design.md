# Recursive scene design
**Document Revision:** 14

RSD produces an art plan only. The Art Director owns the intended experience, composition, visual relationships and critique. The caller owns architecture, implementation, controls, rendering, physics, accessibility, tests and delivery. Keep `scene_plan.json` separate. A region may describe a mass of light, a crowd or a rhythm of silhouettes. It need not correspond to a class, mesh, component or draw call.

## Read the brief before composing

Preserve the subject, setting, dimensions, required motifs, exclusions, category counts, object counts and requested complexity. Choose unspecified categories and objects yourself from the setting, period, use and mood. Describe dimensions in delivery pixels. Record world scale separately when relevant. If dimensions are missing, choose a representative canvas and disclose it. Distinguish user constraints from artistic choices.

The caller records the constraints once in `art_brief.json`. This input is independent of the plan. Always supply `size`. For depicted environments, physical objects and game or film scenes also supply `scene` and append `--require-scene` to the single plan check. Pure interface layouts, abstract marks and legacy briefs can use the base format. For example:

```json
{"size":[1600,900],"kinds":2,"objects":5,"max_depth":2,"children":2,"per_node":{"rider":3},"min_pixels":8,"scene":{"rider":"subject","lamps":"group"}}
```

- Count physical subjects or props once in the inventory. `kinds` counts distinct categories and `objects` sums their quantities. Use consistent singular names. A rider's sleeve adds detail without adding a second rider. Use optional `"inventory":{"lamp":4}` to lock quantities for named categories. Leave all unspecified choices to the artist. Compare the resulting inventory with the original brief during art review.
- L0 is the whole. Use the requested depth, default four expansions. Use the requested exact number of direct children for each eligible parent. A named `per_node` count overrides the general count. When unspecified, choose at least two meaningful parts or explicitly plan a single focal insert with `children: 1`. More siblings describe more distinct aspects of one whole. More depth reveals finer structure within each aspect.
- Stop at the depth limit, when either displayed dimension is **at or below** the requested threshold (default 8 pixels), or at an indivisible mark with a specific reason. A small icon's visual threshold is independent of its interaction target. Never inflate sizes, invent filler or silently lower depth. If no path can reach the requested depth, report the conflict and the achieved depth to the caller.

## Make one scene, then refine it

1. **Whole.** Start with one observable moment: who is doing what, where, and what just happened? For an interface use the user's next decision. Reuse the caller's two treatments or compare two thumbnail ideas once. Choose a dominant silhouette and name its actual node in `focus_id`. At thumbnail size trace the eye from entry to focus to a quiet exit. Set one viewpoint, horizon, light source and value hierarchy.
2. **Masses.** Lay out the entire frame before deepening. Establish scale from a familiar object, ground weight through contact and reserve breathing room around the focus. A foreground overlap can frame the action. A bright background sign can steal it. Vary density and compress distant contrast.
3. **Parts.** For each child state in `purpose` how it completes its parent. A roof sheds rain, a gutter collects it, a puddle below catches the same light. Keep physical ownership distinct from visual influence. Give the gutter to the building and the puddle to the street. Describe their shared cause in the intent. A parent must still read as the intended whole when its parts are seen together.
4. **Relationships.** Anchor each sibling group with its first part. Connect each subsequent part to an earlier sibling using `peer` and a specific `relation`. Explain how alignment, gesture, occlusion, counterweight or reflected light changes the reading. Check scale, perspective and light across adjoining groups. Avoid merely stating that two objects coexist.
5. **Detail.** Refine breadth first within the requested limits. Derive detail from use, material and environment. Concentrate sharp edges and small highlights near the action. Repeat a motif with variation elsewhere. At each layer ask what would be lost if an element disappeared. Remove redundant decoration or replace it with a consequential detail. Group repeated objects with quantity and variation where allowed. Never pad the plan to make it look elaborate.

## Design a lived-in scene

Before decomposition assign stable IDs in the brief's `scene` map. Include the focus and each important composite subject, repeated family and dominant natural surface visible at the intended framing or closest supported view. Pick representative families once. Compare selections with the original request so secondary props do not disappear. Apply these decisions in the same breadth-first pass.

- **Stage the event.** On the root describe `foreground`, `middle` and `distance` separately. Connect them through one cause. A ferry just unloaded, so wet tire tracks cross the near ramp, a taxi loads crates in the middle and departing wake breaks distant reflections. Plan secondary activity, a telltale trace of earlier action, a scale cue, occlusion and a quiet interval. For a studio subject use support, subject and backdrop. Keep intentional emptiness. Squint at the value masses before adding clutter.
- **Subject.** Record `silhouette`, `construction`, `material` and `contact`. Follow one diagnostic feature per selected composite with `detail_id` pointing to a direct child. Continue on that child to the requested depth or pixel stop, omitting the link at the end. Choose a divisible feature rather than terminating on an atomic shortcut. Other branches retain ordinary stops. For example L1 taxi with a tapered cabin and wheel cutouts, L2 recessed wheel assembly, L3 machined rim with inset spokes, L4 worn bevel catching a broken strip of sky. Give neighboring panels seams, glazing depth and fitted lamps where visible. At shallow depth describe those cues within the permitted decisions. A colored box and cylinders belong in the graybox.
- **Group.** State the organizing cause in `placement`, non-color differences in `profiles`, gaps and facing in `spacing`, and the shared or contrasting `material` response. These fields also apply automatically to quantity above one. Keep shelf rails and weight support. Cluster goods by use, vary bottle necks, foil pouches, cartons, labels and fullness, leave a gap where stock was taken and turn the next carton toward it. Respect deliberately identical stock and explain the regularity. Avoid independent random rotations. Reuse a small family of variants across the group.
- **Surface.** Describe `broad` structure, distinct `fine` breakup, an environmental `mask` and `material`. For water, wind stretches wave bands, cross ripples break their edges, shelter calms the lee and glints occur only on facets reflecting the source toward the eye. For grass, moisture shapes patches, blade lengths and lean vary within tufts, foot traffic exposes soil and low sun lights blade edges. Avoid uniform sparkle points, repeated stamps and equal-strength noise everywhere.
- **Light the whole.** Specify source direction, softness, sky fill and shadow color in root `light`. For each material name a visible response to that same light. Contrast broad rubber falloff, narrow paint highlights and transparent glass with interior depth. Locate contact darkness, cast shadow direction, bounce and reflected neighbors. For stylized work translate these cues into the chosen value shapes and edge language.

### Independent object detail

For visible composite objects including stars, planets, plants and merchandise, append `--require-prototypes` to the same scene check. Before planning, select each distinct construction family visible in the closest supported view, including secondary goods. Add a brief field such as `"prototypes":{"soda":{"owner":"stock"},"can":{"owner":"stock","depth":2,"depth_basis":"User specified O2 for cans"}}` where stock is a scene group or subject. One owner can hold several families. Reuse each named design across shelves and vary facing, stock levels, labels and wear according to use. Specify reuse in the other groups' variation. Preserve physical counts only on inventory rows.

L levels still govern placement and the existing scene detail path. O levels start at the object even at L4. Default to four local expansions independently of max_depth. Honor explicit object depth via depth on each affected family. Respect an explicit combined cap. A thin distant mark can finish at O0. Use the object's displayed size, never the shelf's. Stop when either dimension reaches min_pixels or below. Keep distant versions legible with simpler silhouettes. Do not create additional scene children, nested prototypes or per-instance checks for local detail.

Keep the original depth request. With no specified limit use L4 and O4. For each override record `depth_basis` on the brief or affected prototype with the user's instruction. Never shorten to L2 for convenience. Use actual projected dimensions at the closest supported view for pixel stops. If the scene cannot reach the required level, report the conflict. In prototype mode cover every subject and group with a representative prototype. Split visually distinct families even within a group. Check the original object list for omissions before writing.

On the owner's existing row add a `prototypes` map with exactly those family keys. Each value is an ordered O0 through On path. Each next part belongs to the preceding one. At nonterminal O0 map at least two distinct visible parts to concrete visual cues in `features`. Include all defining parts. In each intent explain attachment, material response and visible purpose. Follow one diagnostic feature down the path. Example value for soda:

```json
[
  {"part":"bottle","size":[90,210],"features":{"glass":"Green shoulder bends the sky reflection","label":"Cream paper wraps behind the contour","cap":"Copper edge overlaps the neck"},"intent":"Green glass shoulders frame a cream label and copper cap"},
  {"part":"cap","size":[45,26],"intent":"Rolled metal skirt overlaps the glass neck"},
  {"part":"skirt","size":[42,18],"intent":"Crimped edge casts a thin shadow on the seal"},
  {"part":"crimp","size":[12,14],"intent":"Pressed ridge bends into a recessed valley"},
  {"part":"lip","size":[8,4],"intent":"Worn edge catches a broken copper glint"}
]
```

For a planetary viewer separate the star's mottled surface and fading corona, a rocky world's coasts, cloud shadows and atmospheric rim, and a ringed world's band gaps, tilt and occlusion. Trace one path such as planet, ring system, inner band, gap edge, thin lit ridge. A list of spheres or palette changes cannot convey those relationships. Keep orbital direction and timing in engineering tests.

Inspect one near crop per important family and a distant cluster in the existing capture review. Check that the defining feature survives, scale is credible and instances share construction without uniform placement. The checker verifies declared paths and stops. Art review must catch missing families and implausible part relationships.

At the end critique the weakest relationship against the original moment. Revise the relevant decisions once and explain the visible effect. Preserve the inventory and intentional empty space. Record only the final plan. No intermediate checker runs or separate essays.

## Deliver one art plan

Write `art_plan.jsonl` in reading order within each level. Each line describes one design decision. Use stable IDs, positive displayed width and height, a role within the whole, and a concrete visual intent. Each sibling needs a distinct `intent`. Omit peer fields on the anchor. Group identical motifs instead of copying the same intent. Optional `children` fixes a local count within the brief. For atomic marks use `atomic: true` and `why_atomic`. Finish with the Art Director's critique, the revision actually incorporated and its rationale.

```jsonl
{"id":"street","focus_id":"rider","parent":null,"size":[1600,900],"role":"Dusk commute","intent":"A lone rider leaves the warm market for blue rain","focus":"Amber cap","palette":"Slate blue and amber","light":"Low warm light from left","composition":"A diagonal road opens into quiet sky at right","foreground":"Wet curb cuts across the frame","middle":"Rider crosses the last pool of market light","distance":"Lamp rhythm dissolves into mist at the bend"}
{"id":"rider","purpose":"Carry the departure into the open street","parent":"street","size":[410,520],"role":"Moving silhouette","intent":"Forward lean echoes the road","kind":"cyclist","quantity":1,"silhouette":"Bent back over two open wheels","construction":"Raised collar overlaps the helmet strap","material":"Wet cloth catches a broad amber rim","contact":"Two compressed tire shadows trail right","detail_id":"cap"}
{"id":"lamps","purpose":"Show how far the rider has left the market behind","parent":"street","size":[8,140],"role":"Distance markers","intent":"Broken amber rhythm","kind":"lamp","quantity":4,"variation":"Dim and shorten toward the bend","peer":"rider","relation":"Lead the eye back to the cap","placement":"Follow the street bend","profiles":"Twin globes near market, single posts beyond","spacing":"Wider gap at crossing","material":"Frosted glass softens amber cores"}
{"id":"cap","purpose":"Separate the head from the sky","parent":"rider","size":[65,38],"role":"Focal accent","intent":"Sharp amber crescent against blue"}
{"id":"coat","purpose":"Make the forward movement legible","parent":"rider","size":[170,210],"role":"Gesture","intent":"Wet slate folds trail left","peer":"cap","relation":"Repeat the crescent at lower contrast"}
{"id":"cycle","purpose":"Support the rider and establish road scale","parent":"rider","size":[400,230],"role":"Ground contact","intent":"Two dark arcs at road level","peer":"coat","relation":"Counter the coat diagonal with a stable wheelbase"}
{"critique":"The lamps rivaled the cap","revision":"Dimmed distant lamps and reserved sharp edges for the cap","rationale":"The diagonal now ends at the rider"}
```

Run `python3 "$skill_dir/scripts/check_scene_tree.py" art_plan.jsonl --art-brief art_brief.json`. This checks the written contract only. It reads one record at a time and indexes compact plans in memory and larger plans on temporary disk. No level totals, projected growth or all-pairs comparisons are needed. Use a shared motif with quantity and variation for repeated objects. Explicitly distinct parts still need individual decisions. If resources run out, report incomplete coverage and preserve the plan.

The Art Director judges the plan. Describe the intended visual result without claiming that it was rendered. Return the plan and unresolved constraints to the caller. For a design-only request, finish here. For product work the caller builds the scene, compares actual captures against the plan at delivery size, corrects visual drift, and independently tests behavior and motion. The implementation carries binding self-checks: each instantiated member asserts its planned family and the support it rests on, and declared counts are reconciled against instantiated counts rather than merely disclosed. Use the existing sensory review for sound and combined media.

**Caller capture review.** Reuse the existing before/after captures. Inspect the whole frame at thumbnail size for a readable event, depth and focal contrast. At delivery resolution crop the selected feature, a repeated cluster and a surface where present. Check the silhouette and joins against the plan, compare neighbors in grayscale for color-only clones, and look for repeated highlight spacing across patches. Inspect contact, shadow direction and distinct material edges. For moving views use a second existing view or time sample to catch sliding textures and highlights stuck to the screen. Record the strongest mismatch and compare the same region after repair in the existing aesthetic review. Missing views remain unverified. No per-node renders or additional review loop.

For depicted scene delivery follow [render evidence](design-review.md#render-evidence) in the caller. Keep the plan and brief beside review.json. Freeze the visual targets before building. A passing plan certifies written structure only.

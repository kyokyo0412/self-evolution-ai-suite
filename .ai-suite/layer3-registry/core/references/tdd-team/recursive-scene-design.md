# Recursive scene design (Art Intent Edition)
**Document Revision:** 9

Positioning: this is an artistic creation workflow, not an engineering implementation workflow. It decides what the work should look like and why it reads well; it does not decide how to draw it. Rendering, coordinate math, screenshots, size measurement, validation scripts, code generation and schema checking belong to implementation skills. The output of this workflow is design intent, the design logic tree, hierarchy and rhythm notes, and art review records: art directives for the implementation skill, not an engineering contract for a checker. This workflow runs as the caller's Phase 2 art substep. Keep the caller's acceptance checklist and control contracts, and keep `scene_plan.json` unchanged. A review record cannot prove that interactive controls work; after the final review pass or a blocked render, resume the saved engineering task and return to the caller for implementation, integration, regression and handoff.

Use this workflow for new or substantially redesigned screens, illustrations, compositions, animations, and game scenes. Pick one representative moment before applying the direction across the product. For work without a visual canvas, apply the same intent-first discipline to audio: state the narrative, the focal cue and the pacing before refining individual cues.

## 1. Art intent first: five answers

Before expanding any part, answer five questions. The five answers form the Art Intent and govern every later design decision. Record them in the existing design review record before the first expansion.

1. **Narrative** - what the work says, in one sentence. Not "a living room" but "a living room someone just left: the tea is still steaming, the television is on, and no one is watching it." The narrative decides which details deserve to exist and which are deliberately omitted.
2. **first_read** - what the viewer notices in the first second. It can be an object, a patch of light, a movement, or a color relationship. It must be unique and explicit: a frame with three first reads has none.
3. **focal_path** - the route the eye takes from first_read. A good composition has a describable path of three to five stations, each connected to the next by value contrast, a leading line, a color echo, or a narrative cue. The path is not "scan left to right"; it is "see the warm light here, get led to the silhouette there, then get pulled back to the foreground by a reflection."
4. **negative_space** - what is deliberately left empty. Negative space is not "nothing was drawn here"; it is kept space that lets the hero breathe, gives the eye a resting point, and keeps the frame from crowding. A design without negative space reads as stifled no matter how much detail it carries.
5. **hierarchy_intent** - the contrast strategy between hero and supporting. It is not "draw more detail on the hero": the hero gets high contrast, high saturation, and sharp edges; supporting gets compressed values, reduced saturation, and soft edges; background gets the simplest silhouette. Hierarchy is distinguished by visual weight, not by which branch expanded more levels.

## 2. Design logic: parent-child is composition, not envelope

A child belongs to its parent because it belongs to the parent in the design logic, not because it sits inside the parent's box. Spatial position is an implementation result, not the definition of a relationship.

### 2.1 Six relation types

Every child declares one relation type to its parent. The relation type decides why the child exists:

| relation_type | Meaning | Test | Example |
| --- | --- | --- | --- |
| `part_of` | Indivisible component | Without it the parent's identity or form is incomplete | Eyes belong to the head; a door handle belongs to the door |
| `functional_support` | The parent provides a functional surface | The child's use depends on the parent's surface or structure | A tabletop supports a cup; the floor supports a sofa; a shelf supports books |
| `affordance_bearing` | The child carries a use or perception possibility of the parent | The child is the carrier of an action or experience | A handle carries "pull open"; a screen carries "watch"; a lampshade carries "soften light" |
| `containment` | Logical containment, not physical envelope | The parent functionally or narratively includes the child | A living room includes the sofa group; a bookshelf includes book branches; a character includes clothing layers |
| `assembly_member` | Independently existing, assembled here as a component | The child has its own complete identity but appears as a component in this scene | A wheel assembled to a bicycle; a remote resting on the coffee table; a vase on a cabinet |
| `decorative_attachment` | Decoration or signage attached to the parent | The child carries expression, not function | A painting on the wall; a storefront sign; carved ornament on furniture |

Identity test: if you cannot answer "without this child, which design identity of the parent would be incomplete?", the child should either be an `assembly_member` (it exists independently and simply happens to be here) or be deleted. It may be filler, not design.

### 2.2 design_role: name by function, not by position

A child's `design_role` states the role it plays in this design, never where it sits or what it looks like: `primary_seating` rather than `sofa_1`; `contact_surface` rather than `cushion`; `visual_sensor` rather than `eye`; `media_focus` rather than `tv`; `shared_surface` rather than `coffee_table`. The role answers "what is it for?", not "where is it?" or "what shape is it?".

### 2.3 affordance: the carrier of design value

Every non-atomic node may declare the affordances it carries - what the part lets the parent or the user do, or feel. A sofa carries `sit`, `recline`, `social_anchor`; a coffee table carries `shared_surface`, `reachable_rest`, `visual_anchor`; an eye carries `gaze_direction`, `expression`, `attention_cue`; a door handle carries `grasp`, `pull`, `open`; a lampshade carries `diffuse_light`, `glow_shape`, `warmth_projection`.

The key judgment: a detail that neither carries a new affordance nor strengthens the expression of an existing one (through material, wear, or light) is redundant by design. This is the criterion for reasonable detail - not "more detail", but "every detail does design work".

### 2.4 parts map: functional composition, not spatial zoning

Before expansion, a parent declares its `parts` map - the functional composition of the design object, not a division of space: a person -> head, body, hands, feet (each `part_of`); a head -> eyes, nose, ears, mouth (each `part_of`, each carrying a different affordance); a living room -> sofa group (`primary_seating`), television group (`media_focus`), coffee table (`shared_surface`), lighting (`ambient_light`); a sofa -> seat cushion (`contact_surface`), backrest (`support_surface`), armrest (`boundary_support`), feet (`ground_contact`). The order of the parts map is the order of functional importance: the first entry is the reference part that defines the parent's identity, and every later part answers "what else does this whole need?".

## 3. Hierarchy and rhythm: hero, supporting, background

Hierarchy is distinguished by visual weight, not by expansion depth. This is a core divergence between this artistic workflow and an engineering scene contract.

| Weight | Visual strategy | Detail density | Contrast | Saturation | Edges |
| --- | --- | --- | --- | --- | --- |
| Hero | First read; core station of the focal_path | Highest: material, wear, seams, reflections, micro-narrative | High | High; brand and accent colors allowed | Sharp, with rim light |
| Supporting | Narrative environment that supports the hero | Medium: functional parts complete, no piled micro-detail | Compressed value range | Reduced | Soft |
| Background | Spatial or atmospheric base | Lowest: silhouette and color masses are enough | Lowest | Near neutral | Softest; may blur |

Key constraint: the structural completeness of supporting and background must not fall below that of the hero - they may carry less detail, but they must not be half-drawn. A supporting sofa should look like a sofa, not a grey box. Hierarchy is a difference in contrast, not a difference in completion.

Detail breathes: a good frame carries a dense-sparse-dense rhythm. Hero areas hold dense detail, breathing room surrounds them, supporting areas return at medium density, and background stays thin. The anti-pattern is uniform mid-level detail across the whole frame: it reads flat, with no focus and no breath.

Repeated elements need a variant grammar: chairs, windows, trees, and pedestrians of the same kind must differ visibly or functionally - angle offset, color change, open/closed state, wear level, attachments, labels, count. Identical repetition is design laziness: it says the designer did not treat each instance as its own design object.

## 4. Artistic granularity: when decomposition stops

The stopping condition is artistic granularity - decomposition no longer produces design value at that scale - not a pixel threshold. Stop when any one of these holds:

1. **Visually unreadable**: further detail is invisible at the target viewing size. Implementation skills may supply size and visibility measurements, but the judgment stays with the designer.
2. **Functional atom**: no independently nameable design part remains. An eye may divide into pupil, iris, lid, and lashes if scale and design need it; a pupil should not be forced into "left half / right half" unless the task is a micro material study.
3. **Affordance complete**: further decomposition produces no new affordance and does not strengthen the expression of an existing one. The sofa's `sit` affordance is carried jointly by cushion, backrest, and armrests; once those exist, splitting a cushion into halves adds no design value.
4. **Narrative saturated**: further detail tells no new story and only repeats known information. In "a living room someone just left", the cup, the tilted cushion, and the half-open curtain already tell the story; a fifth "someone was here" cue is over-narration.
5. **Depth limit**: the preset recursion depth is reached (default 4, root L0). This is a hard cap against infinite subdivision.

Judgment belongs to the designer. Implementation skills may provide size, rendering, and visibility information; whether a detail is still worth existing is decided by this workflow's artistic judgment.

## 5. Art review: five dimensions, not a checker PASS

After every layer expansion, run a five-dimension art review on the full frame. The review asks "does this frame read correctly?", not "is the JSON valid?". It is performed by the designer (a human or a visually capable model) and does not depend on a mechanical checker.

1. **Composition**: is first_read clear? Does focal_path flow in the intended order? Is negative_space deliberately used? Is the silhouette readable when the frame is squinted at as black-and-white masses?
2. **Value structure**: do dark, mid, and light groups form a clear hierarchy? Does the hero stand out in value (highest contrast, or an extreme of brightest or darkest)? Is supporting compressed so it does not compete? Are there value-averaged regions that read flat?
3. **Color and light**: is the light vector consistent across highlights, cast shadows, and bounce? Does color temperature tell the story (warm interior vs cold exterior; dusk vs deep night; morning light vs neon)? Do materials match the light (metal gets sharp speculars, cloth soft diffuse, wet ground mirror)? Is the palette restrained, without colors added merely for richness?
4. **Hierarchy and rhythm**: does the hero truly dominate - cover it and does the frame lose focus? Is supporting quiet enough, or is it stealing the scene? Does detail density breathe with a dense-sparse-dense rhythm? Do repeated elements carry variants, or do they read copy-pasted?
5. **Narrative and emotion**: what does the frame say, in one sentence? Does the emotion reach the intended state? Are there cues told but unfinished, or redundancy told too much? Do details serve the narrative rather than show off?

Review output: each dimension receives pass, needs_work, or fail, with one concrete observation naming the region, the node, or the problem. needs_work and fail must carry an actionable correction direction, not a vague "not good enough". Keep every review record (text plus capture references) with the scene. Review is a continuing dialogue, not a one-time gate: a needs_work found at one layer must be answered at the next.

## 6. Iteration rhythm: whole first, parts after, re-view the whole at every layer

Never drill one hero branch to depth while other regions remain grey boxes. After every layer, re-view the whole frame: at this layer's completion, do composition, value structure, and hierarchy still hold? A region that looks empty because other regions are not yet expanded is a normal intermediate state; a region that breaks the whole balance by over-expansion is a design error and must be rolled back or adjusted.

Recommended rhythm:

- **L0 intent**: fix the Art Intent - narrative, first_read, focal_path, negative_space, hierarchy strategy.
- **L1 whole skeleton**: all major regions or object groups in place at once, even as rough silhouettes. Run the first whole-frame art review: composition and value structure must hold at this layer.
- **L2 functional parts**: expand every L1 region into functional parts by design relation. Whole-frame review: hierarchy and rhythm must be readable at this layer.
- **L3 detail and material**: hero regions receive detail and material first; supporting regions receive functional completeness. Whole-frame review: does detail density breathe?
- **L4+ micro-narrative**: wear, seams, labels, reflections, and micro-narrative cues, judged by artistic granularity. Final art review.

## 7. Division of labor with implementation skills

This workflow does not handle: rendering, screenshots, coordinate computation, or size measurement; JSON schema definition, checker scripts, or automated validation; code generation (SVG, Three.js, HTML, Canvas); pixel thresholds, depth counts, or `--coherence`-style mechanical rules. Implementation skills own those.

This workflow outputs to implementation skills:

- **Art Intent**: narrative, emotion, first_read, focal_path, negative_space, and the hierarchy strategy.
- **Design logic tree**: parent-child relation types, design_role, affordances, and the ordered parts map.
- **Hierarchy and rhythm notes**: visual strategy per weight class, detail density distribution, and the variant grammar for repeated elements.
- **Art review records**: the five-dimension review per layer, with actionable correction directions.

Implementation skills translate these art directives into coordinates, materials, and rendering code, and return the rendered result for the next review round. The relationship is a separation of design and implementation, not a separation of design and validation. When implementation tooling structurally validates a materialized scene tree, that validation is engineering evidence for the implementer; it never replaces or gates the art review above.

## 8. Minimal operating flow

1. Write the Art Intent: five sentences - narrative, first_read, focal_path, negative_space, hierarchy strategy.
2. Design the L1 skeleton: list every major region or object group, each with its relation_type (usually `containment` or `assembly_member`), design_role, and affordances. Hand it to the implementation skill to render.
3. First art review: the five dimensions, focused on composition and value structure. Record correction directions for every needs_work.
4. Expand L2 functional parts: every L1 node expands by its parts map into functional parts, labeled `part_of`, `functional_support`, `affordance_bearing`, or another relation. Render; review hierarchy and rhythm.
5. Expand L3 detail: hero regions receive material, wear, and micro-narrative first; supporting regions receive functional completeness. Render; review detail density and color-light consistency.
6. Expand L4+ micro-narrative: judge continuation by artistic granularity. Render; final review.
7. Re-view the whole frame at every layer. Any expansion that breaks the whole balance is rolled back or adjusted.
8. Final delivery: the design logic tree, every layer's art review records, and the final work.

For audio, listen to the full mix before refining cues and review timing and balance in context; size and pixel information applies only to visuals.

## 9. The bottom line

Detail is not the goal; design value is. A detail exists because it carries an affordance, tells a piece of the narrative, or strengthens the hero's visual weight. If it does none of these three, it should not exist - however refined it is. Every rule in this workflow serves that one line: make every detail do design work.

# Recursive scene design (All-Level Breadth-First Edition)
**Document Revision:** 7

This is a Phase 2 art substep only. Keep the caller's acceptance checklist and control contracts. Level-by-level breadth-first ordering applies only to visual and sensory expansions; it does not gate independent logic, tests, or input wiring. Keep `scene_plan.json` unchanged. A checker PASS permits only the proposed layer expansion. After the final `LN` pass or a blocked render, resume the saved engineering task and return to the caller for implementation, integration, regression, and handoff. A capture cannot prove that interactive controls work.

Use this workflow for new or substantially redesigned screens, illustrations, compositions, animations, and game scenes. Pick one representative moment before applying the direction across the product. For work without a visual canvas, use the staged listening workflow below.

## 1. Set recursion depth from user input (Default N = 4)

1. **Resolve target depth `N`:** Read the user's requested recursion depth `N` (where root is `L0`, so `N` recursive expansions reach `LN`).
   - If the user explicitly specifies `N` (e.g., `N = 3`, `N = 5`, or "six levels"), lock `max_depth = N`.
   - **If the user does not specify a depth, default to `N = 4` (`L0` through `L4`).**
2. Set `min_pixels` to the requested positive integer P. Default to 8 only when unspecified. Depth and pixel threshold are independent.
3. **Lock the contract:** Copy `N` and `P` into the acceptance checklist before `L0` and pass `--depth "$N" --min-pixels "$P"` independently to every checker call. Do not derive `N` from a partially generated tree or lower `max_depth` mid-run to fit a shallow render.

## 2. Expand every level breadth-first (`L0` -> `LN`)

Advance the entire composition **one full depth level at a time**. Do not drill a single branch to `L3` or `L4` while sibling branches remain at `L1` or `L2`. Every eligible node at `Lk` must expand to `L(k+1)` and pass full-frame context review before any node advances to `L(k+2)`.

1. **`L0` — Stage, framing, and global style:**
   - Choose the target viewport, camera/frame, and intended first read.
   - Set `global_style` (`light_vector` in `[-1, 1]^3` and a hex `palette`) and capture the base stage at delivery size.
   - Pre-declare all major `L1` regions in root's `planned_children`.
2. **`L1` — Full-frame primary regions (Breadth-First Pass 1):**
   - Expand the root into all declared `L1` regions in a single layer pass (foreground framing, hero subjects, active mid-ground, ground plane, background architecture/environment).
   - Block out silhouettes, proportions, perspective grid, overlaps, and negative space. For UI, verify reading order and primary actions at the narrowest supported width.
   - Render the whole frame, inspect proportions and focal hierarchy, and record `review` before unlocking `L2`.
3. **`L2` — Structural sub-assemblies across ALL regions (Breadth-First Pass 2):**
   - Expand **every** non-atomic `L1` node—both `hero` and `supporting`—into distinct structural sub-components (e.g., canopy, counter, character rig, puddle reflections, alley billboards, HVAC clusters).
   - Reserve `planned_children` for `L3` across the entire frame so secondary zones receive real architectural/anatomical structure rather than flat color fills.
   - Render and inspect the full composition to verify cross-region scale and spatial alignment.
4. **`L3` — Functional parts, props, and purposeful variation (Breadth-First Pass 3):**
   - Expand **every** eligible `L2` node across the whole canvas into functional parts, individual props, garments, signage typography, cabling, foliage clusters, or UI sub-controls.
   - Group repeated assets by shared base geometry, then introduce purposeful per-instance variation across the frame (pose offsets, wear states, clutter placement, lit/unlit states).
5. **`L4` (and `L5..LN` when user sets `N > 4`) — Micro-detail, material seams, and surface storytelling (Breadth-First Pass 4+):**
   - Expand **every** eligible node at `L(k-1)` across the canvas to add fine visual density: material seams, bevel highlights, rivets/fasteners, surface wear/rust, decal graphics, contact shadows, specular reflections, and ambient particles (rain streaks, steam wisps, dust).
   - If `N > 4`, use `L5+` passes for sub-surface textures, pixel dithering/micro-patterns, fine typography/iconography, and secondary bounce-light accents across all qualifying nodes.

## 3. Balance Hero vs. Supporting without starving detail

- **Equal structural depth, controlled visual weight:** `supporting` branches expand breadth-first alongside `hero` branches all the way to `LN` (unless stopped by the pixel threshold). Do **not** leave `supporting` branches unexpanded or sketchy.
- **Hierarchy via value and contrast:** Differentiate `hero` vs. `supporting` through value range, saturation, and edge contrast—keep high local contrast, saturated accents, and crisp specular highlights on `hero` nodes while using compressed value ranges, atmospheric desaturation, and softer contrast on `supporting` nodes.
- **Inherit style strictly:** Copy `global_style` (`light_vector` and `palette`) into every node's `style` record. Keep highlights, cast shadows, and bounce light consistent with the root light vector across every branch at every level. Any style or framing change invalidates affected captures and requires re-review before advancing to the next level.

## 4. Minimum detail density & stopping rules

- **Pre-declare breadth at every expandable layer (`L0` to `L(N-1)`):** Every expandable node below `max_depth` must declare `planned_children` (at least 2 distinct child role IDs unless wrapping a single high-detail focal insert marked `focal_insert: true`) when created. Avoid empty wrapper nodes, filler boxes, or invisible subdivisions.
- **Fine-detail stopping threshold:** Stop subdividing a node **only** when:
  1. The node reaches `depth == max_depth` (`N`, defaulting to `4`), OR
  2. Either displayed dimension is strictly below `P` pixels at delivery size, OR
  3. The node is a genuinely indivisible primitive (`atomic: true`, such as a single raindrop streak, wire strand, or LED dot) — never mark composite objects `atomic` early to save steps.

## 5. Validate each breadth-first layer proposal

Maintain `scene_tree.json` with a flat `nodes` dictionary keyed by stable IDs:
- All nodes include position, size, atomic, priority, depth and style. Root node: `parent: null`, `depth: 0`, `priority: "hero"`.
- Child nodes: `parent: "<parent_id>"`, `depth: parent.depth + 1`, `priority: "hero" | "supporting"` (branches inherit `"supporting"` once marked), `position: [x, y]`, `size: [w, h]` (positive integers), `atomic: boolean`, `style` (copied from `global_style`), `planned_children` (required only for expandable nodes, omitted for terminal nodes), and `review` (added only after inspecting a nonempty capture).

Before applying each layer expansion `L(k) -> L(k+1)`, write all proposed child nodes for the active frontier of level `k` into `proposal.json` and validate:

```sh
python3 "$skill_dir/scripts/check_scene_tree.py" scene_tree.json proposal.json --mode bfs --level "$NEXT_LEVEL" --depth "$N" --min-pixels "$P"

```

Use the complete proposed tree, retaining prior nodes and settings. Give each child a globally unique ID. The checker compares direct children with each parent's plan. For a large scene, validate submitted nodes locally. Never generate a hypothetical tree, compute layer totals or enforce global growth ratios. Keep requested quantities in the product brief and report unverified totals honestly. Full JSON snapshots must still fit in memory.

Set `interactive: true` on controls. The hit area defaults to the displayed size. For a smaller visual icon specify the actual `hit_size: [width, height]` separately. Both hit dimensions must be at least 24 pixels. Only the displayed size controls subdivision. Exactly P by P remains eligible.

After approval, render the layer and inspect the full frame. Add a relative `review` path to each new node. Nodes may share the same nonempty capture inside the tree directory. Before acceptance run `python3 "$skill_dir/scripts/check_scene_tree.py" scene_tree.json --mode bfs --final --depth "$N" --min-pixels "$P"`. A short tree remains incomplete. Resume independent engineering work if visual review is blocked.

For audio, listen to the full mix before refining cues. Review timing and balance in context. Pixel thresholds apply only to visuals.

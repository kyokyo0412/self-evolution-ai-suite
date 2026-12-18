# Open design resources
**Document Revision:** 1

## Direction before implementation

This section adapts Anthropic's [Frontend Design skill](https://github.com/anthropics/skills/blob/dbd4588f9e1033efb41dad4bef2f7947c8993d44/skills/frontend-design/SKILL.md) under [Apache 2.0](frontend-design-LICENSE.txt). AI Suite rewrote the guidance and extended it to interactive media and evidence review.

1. Pick one real user moment and write its intent in one sentence. For a site, choose the first meaningful viewport. For an app, pick a decision in an operating state. For a game, choose a playable moment. For sound, choose a cue in its real timing and mix.
2. Make a small set of decisions before styling. Specify what draws attention first, the role of each type or color treatment, and one characteristic image, rhythm, texture, or sound from the product's subject. Prefer assets that communicate something specific. Decide what the user can understand from what remains if you remove each decorative element.
3. Run a substitution check on the plan. If the exact composition and treatment still fit an unrelated brief after swapping in its heading and logo, revise one structural choice before implementation. Change the reading order, proportions, image treatment, movement, or sound motif based on the actual subject. Preserve any product conventions users depend on.
4. Prototype a representative slice before scaling it. Compare two treatments under the same constraints, choose against the user intent, implement the choice, and inspect the result. Use the [design review](design-review.md) to record the revision and its effect.

### Worked slice

A small game asks players to notice that a door has unlocked while moving through a busy room. Try a large particle burst and a brief silhouette change on the same door sprite. Test both during play, with the same camera and background. Try a short cue against silence, at matching playback settings. If the burst hides the exit, reduce the background activity or use the silhouette change. Replay the selected combination with sound muted and confirm that the door remains readable. Before repeating it across rooms, capture the initial and revised moments and explain which visual or audio decision made the exit easier to recognize.

## Reviewed sources

Prefer suitable project assets and existing design conventions. Use the catalog when a resource serves the brief. Open the specific source and verify its revision or downloaded license before adoption. Use the smallest useful subset.

| Source | License and integration | When to use it |
| --- | --- | --- |
| [Anthropic Frontend Design](https://github.com/anthropics/skills/tree/dbd4588f9e1033efb41dad4bef2f7947c8993d44/skills/frontend-design) | Apache-2.0. The adapted planning workflow ships above with its original [license](frontend-design-LICENSE.txt). | Give a web page or interface a composition and typography system grounded in its subject. |
| [IBM Carbon Motion](https://github.com/carbon-design-system/carbon/tree/main/packages/motion) | [Apache-2.0](https://github.com/carbon-design-system/carbon/blob/main/LICENSE). Linked reference and optional project dependency. Review the [package's telemetry disclosure](https://github.com/carbon-design-system/carbon/blob/main/packages/motion/README.md) before adopting it. | Compare restrained feedback for frequent actions with more expressive entrance or exit motion for a major transition. |
| [Kenney Tiny Dungeon](https://kenney-assets.itch.io/tiny-dungeon) | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/). Linked asset pack. | Prototype a coherent pixel art scene using related tiles. Check sprite silhouettes at game scale and adjust the scene around its playable objects. |
| [Kenney Interface Sounds](https://kenney.nl/assets/interface-sounds) | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/). Linked asset pack. | Audition a cue for confirmation or feedback. Choose by perceived intent in the running mix and check repeated playback. |

For product use of catalog resources, record the specific resource, upstream license evidence, license identifier, and intended use in the art direction review. For Apache-licensed material, cite where the applicable license and notices are retained and identify modified copies as required. For Kenney downloads, retain provenance with the chosen files and verify the included license. Treat linked fonts, images, services, and dependencies as separately licensed resources. If the license for the exact item cannot be verified, select another resource or create an original one.

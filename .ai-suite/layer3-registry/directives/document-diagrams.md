# Document Diagram Standards

These standards apply whenever a skill creates, updates, or publishes a document containing a diagram, chart, topology, sequence, architecture map, or visual workflow.

## Source and embedding

- Draw each diagram as a standalone `.svg` asset. Embed it in Markdown with a relative image link and descriptive alt text, such as `![Control-plane request flow](assets/request-flow.svg)`.
- Keep the SVG beside the document or in a clear `assets/` subdirectory. Use meaningful filenames and preserve linked SVG assets when revising or cleaning documents.
- Include a diagram only when it helps the reader understand a verified relationship, flow, boundary, or comparison. Split different questions into separate diagrams instead of cramming them together.
- Existing Mermaid diagrams may be preserved or converted when compatibility requires it, but must not be used as the source for new diagrams.

## Visual quality

- Establish one clear reading direction and visual hierarchy. Group related components on a consistent grid; label layers, ownership boundaries, and trust zones where they matter.
- Use aligned shapes, consistent spacing, a restrained palette, a small typographic scale, consistent stroke weights, and accessible text/background contrast.
- Route connectors cleanly around nodes and labels. Avoid crossings, overlapping text, excessive bends, unexplained colors, tiny labels, decorative clutter, gradients used for decoration, and unnecessary 3D effects.
- Keep labels concise but specific. Use distinct shape or line treatments only when their meaning is explained. Maintain generous whitespace and balance the layout at the width where the document will be read.
- Inspect the rendered SVG at its intended document size. XML validity is necessary but does not establish that a diagram is clear or visually polished.

## SVG quality and safety

- Provide a valid SVG root with `viewBox`, plus non-empty `<title>` and `<desc>` elements. Give the Markdown image a meaningful alt description.
- Keep the asset self-contained. Do not include scripts, event handlers, `foreignObject`, external image/font references, or remote CSS resources.
- Parse the SVG as XML and render it in an available browser or image viewer. Check for clipped content, unreadable text, poor contrast, misplaced arrows, and overlap. If visual inspection is unavailable, report it as unverified rather than claiming the diagram is polished.
- For Confluence publication, use the bundled publisher's local SVG image support so the vector file is attached and embedded.

## Negative Constraints

- [X] Do not draw diagrams with Mermaid fences, ASCII/Unicode art, Markdown tables, or character-based flowcharts.
- [X] Do not put SVG markup in a Markdown code fence. Keep the editable vector source in its own `.svg` file.
- [X] Do not replace the editable SVG source with a screenshot or raster-only drawing.

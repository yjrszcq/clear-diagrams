# Modules, legends and annotations

## Palette and output

Use `gray` for ordinary steps or `white` for a quiet alternative. Use `purple`, `teal`, `coral` and `pink` to distinguish roles. Reserve `blue` for information, `green` for success, `amber` for warnings and `red` for errors. Prefer two or three colors. Keep labels self-explanatory and include a legend when colors encode categories.

- Top-level `theme` accepts `auto` (default), `light` or `dark`. Use `grayscale` for a print proof. Auto SVG uses the viewer’s color preference with a light fallback. PNG resolves auto to light.
- Top-level `background` defaults to `auto`, giving transparent SVG and opaque PNG (white or dark according to the theme). Use `transparent` for both formats, or `white` or `dark` to fix the paper and matching theme. For a light document embedded in a dark application, use `"background":"white"`.
- The baseline canvas is 680 units wide with 40 units of breathing room. The renderer can widen dense diagrams. Leave the outer SVG responsive and centered. Keep explanations outside the diagram. Supply accessible metadata in `title` and `desc`.

## Modules and notes

- Define roles with `"modules":{"io":{"color":"gray","label":"Input and execution"},"review":{"color":"purple","label":"Review model"}}`. On a node, actor, local action or example card, use `"module":"review"` and omit `color`. The renderer centers the legend in definition order. Reuse the same mapping across related diagrams and omit unused roles.
- Hide it with `"legend":false` or customize it with `"legend":[{"color":"teal","label":"Local work"},{"color":"purple","line":true,"dashed":true,"label":"Counter feedback"}]`. Long legends wrap. Set a node's `dashed` to true to outline an advisory path.
- Use `"line":{"color":"purple","dashed":true,"arrow":true}` for a dashed purple arrow. Set `arrow` to false for an association. Define line styles separately from module colors. Prefer solid gray for the main execution path so optional work remains distinguishable.
- Use `note` for a diagram-wide annotation. The `footer` array accepts sentences, titled card rows and independent subprocesses. The legend comes last. An example row is `{"title":"Two settings","cards":[{"title":"A","detail":"Parameter 0.1"},{"title":"B","detail":"Parameter 0.2"}]}`. No connectors appear between cards. See [feedback and examples](../examples/flow/safe_cam_merge_feedback_flow.json).
- In `footer`, `{"panel":"Validation","steps":[{"title":"Sample"},{"title":"Review"}]}` connects only its internal steps. Put the panel in `steps` when it is part of the main process.
- For a secondary path with a special meaning, annotate it locally or append a line sample to the role legend with `"line_legend":[{"color":"gray","dashed":true,"label":"Advisory path"}]`. Add `"arrow":false` for an undirected association. See the [review path](../examples/grid/agent_request_review_modules.json). Keep dashed replies, lifelines, group outlines and annotation leaders distinct from optional work.

## Print and accessibility

- Supply both `title` and `desc`. Describe what changes, key alternatives and the final outcome in reading order. For exchanges mention who learns what and when. State the meaning of color or special lines in words. Keep the caption outside the diagram and use the paper's terminology.
- Check the venue's final width, minimum type size and allowed vector formats. For example, `python3 scripts/render.py plan.json --check --width-mm 170 --min-pt 8` tests a 170 mm figure against an 8 pt requirement. Omit either the threshold or both print options if unknown. Increasing PNG scale cannot increase the printed type size at fixed width.
- The read-only check prints JSON. Errors return a nonzero status. Warnings such as a missing description need review. It measures logical bounds, connector collisions and contrast at text centers using known fills and white or dark reference paper. Transparent embeds, different fonts and a final PDF need a visual check in context.
- For print, use `"background":"white"`. For a separate proof use `"theme":"grayscale"` on a copy with a light background. Inspect it at final size. Use titles, line patterns or group names to distinguish roles that look alike. Preserve the color original.

## Corner badges

Use a top-right badge on the edge of a rectangular box to cross-reference a numbered item, such as a check, research direction or requirement. The same ID can recur on several boxes. A box can refer to several IDs. Keep the reading order independent of execution order and sequence message numbers.

```json
{"title":"Review the typeset proof","color":"gray","badges":[1,2]}
```

- Use a nonempty array of distinct IDs. Each ID is one or two digits or Latin letters. Write leading zeros as strings. List badges left to right, usually in the source's order. Wide IDs expand into rounded capsules to preserve 12 px text. Omit the field on unmarked steps.
- Use the same meaning and color wherever an ID appears. The default is purple, independent of the box. Override a row with `"badge_color":"teal"`. Explain the IDs in numbered side boxes, cards, or a note. If one item covers the entire process, describe its scope once.
- Include `{"badge":true,"color":"purple","label":"Applicable check ID"}` in the custom `legend` for a circular swatch. A custom legend replaces the automatic one, so include any module swatches you still need.
- Supported on flow boxes, grid cells, panel steps, cards, sequence actors and local actions. Keep diamonds and message arrows free of badges. If a connector or label would cross a badge, the renderer reserves space inside the top of the box. Shorten crowded lists or use a wider box when the row cannot fit.
- Inspect each reference in both directions. Every badge must lead to the right item and every relevant box must carry its IDs. Use a dashed association without an arrowhead when a side label describes a box without causing a transition.

See the [English](../examples/flow/manuscript_review_badges_en.json) and [Chinese](../examples/flow/manuscript_review_badges.json) review plans.

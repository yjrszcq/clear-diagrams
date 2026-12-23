# Flowchart plans

Copy [K-means](../examples/flow/kmeans.json) for a loop, [DBSCAN](../examples/flow/density.json) for a rejoining branch and outer loop, or [manuscript review](../examples/flow/flow.json) for multiple outcomes, revisions and parallel work.

For the report export workflow, choose the [English](../examples/flow/report_export_workflow_en.json) or [Chinese](../examples/flow/report_export_workflow.json) plan.

Set `type` to `flow`. Supply a [filename](../../SKILL.md#file-naming), `title` and a `steps` array in main-path order. The SVG uses `title` and optional `desc` for accessibility. An optional `note` appears below the diagram.

- Ordinary nodes require `title`. Add `detail`, `color` or a unique `id` when needed. See the [palette](presentation.md) for roles and states. Give every referenced destination an ID.
- Set `decision` to true for a short question in a diamond. Use `next` to label the downward edge and `loop` to return along the left side to an earlier ID. For example, `{"title":"Retry?","decision":true,"loop":{"when":"Yes","to":"send"},"next":"No"}`. A short `aside` has a dotted anchor and a dashed leader on the right. For an obvious local retry use a [repeat subtitle](../examples/flow/data_quality_check.json) such as `"detail":"↻ Check again"`. Keep explicit loops when the return point matters.
- A `left` or `right` node sits beside the main step and takes `when` plus ordinary node fields. It ends by default. Use `to` to rejoin later or `back` to return earlier. Add `return_label` for the action. For example, `"right":{"when":"No","title":"Supply details","back":"check","return_label":"Resubmit","color":"coral"}`. Keep the rail clear of same-side nodes and branch rows for the whole span.
- For columns, insert `{"branches":[{"steps":[{"title":"Check text"}]},{"steps":[{"title":"Check images"}]}]}` after a main step. Each branch has at least one ordinary node. The renderer aligns rows and automatically joins branches if a main step follows. After a decision, put `when` on each branch and omit `next` on the decision. If a path terminates early, use a side node to avoid a false join.
- Keep edge labels short. Explain details inside boxes without repeating upstream text. Use a JSON newline at a natural break in a long name. Preview complex text because the renderer estimates its width.

## Space and connectors

- The default `layout` is `auto`. Two to four steps [share a row](../examples/flow/diagram_design_steps.json) when their text and badges fit. Longer labels use a column. From five steps onward the renderer compares measured dimensions, wrapping, turns, final-row gaps and module changes. Five or six short steps favor two rows. Use `vertical` to force a column or `wrap` to compare only wrapped layouts. See [library digitization](../examples/flow/library_digitization_workflow.json). Decisions and loops keep their main path. Use a [grid](grid.md) for complex layouts.
- Set `relation` on a branch row. Default `parallel` splits a trunk and rejoins with one arrow. Use `comparison` for two or three explicit alternatives, as in [search methods](../examples/flow/document_search_method_comparison.json). Use grid `inputs` for independent sources. Follow the [routing rules](grid.md#routing-rules).
- Between ordinary main steps, set `"boundary":"Trust boundary"` on the first step for a dashed horizontal line with a right-aligned label. Use `"divider":"Online phase"` for a solid divider. See [two boundaries](../examples/flow/prompt_sanitization_boundary_flow.json).
- Use `{"panel":"Quality checks","steps":[{"title":"Sample"},{"title":"Review"}]}` to embed a horizontal subprocess in a dashed frame. See [quality review](../examples/flow/manuscript_quality_review_pipeline.json). Put independent supplementary processes in `footer`.
- A node's `line` controls the next vertical connection. A loop's `line` controls its return. A side node uses `line` for its horizontal connection and `return_line` for feedback or a join. Set `incoming` to true on an independent side input. See [presentation](presentation.md).

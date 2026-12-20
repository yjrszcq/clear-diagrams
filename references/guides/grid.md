# Multiple inputs, groups and lanes

Use `type` set to `flow` with `rows` and `links` in place of `steps` for dependencies across modules, multiple sources, horizontal processing, side paths and alternating row directions. Specify logical rows and columns. The script calculates pixel coordinates.

- Each entry in `rows` is a row of cells. Nodes require a unique `id` and `title` and can include `detail`, `module` or `color`. Use `null` for empty cells, `span` for the number of columns and `tall` for the number of rows. Leave `null` placeholders under a spanning node. Set `center` to true to keep its normal height and center it vertically. See [horizontal comparison](../examples/grid/manuscript_revision_comparison.json).
- In `links` use `["a","b"]` or `{"from":"a","to":"b","label":"Approved"}`. Add `line` to control appearance. Only connect examples that have a real dependency.
- Use `{"from":"a","to":["b","c"]}` for one entry or `{"from":["b","c"],"to":"d"}` for one exit. Align the branches in one row. Ordinary unlabeled links between adjacent rows sharing a source or destination can merge automatically. Use `separate` set to true when each input needs its own arrow. See [request review](../examples/grid/agent_request_review_modules.json).
- Top-level `groups` adds local dashed frames, for example `[{"title":"Automated checks","members":["b","c"]}]`. Keep unrelated cells outside each group's bounding rectangle. See [grouped checks](../examples/grid/document_review_parallel_checks.json).
- Top-level `lanes` lists lane titles and widths from left to right, for example `[{"title":"Client","span":2},{"title":"Server"}]`. A row can use `{"phase":"Online","divider":true,"cells":[{"id":"read","title":"Read"},null,null]}`. From row two onward use a solid `divider` or a named dashed `boundary`. See [offline and online](../examples/grid/document_search_offline_online_workflow.json).

## Routing rules

1. Connect aligned nodes directly. Ordinary splits and joins share a horizontal rail. Put arrowheads at the destination of each outgoing branch. Use one arrow after a join.
2. Only `comparison` and `inputs` qualify for diagonals. Set `relation` to `inputs` on a many-to-one link for [three independent sources](../examples/grid/document_revision_source_inputs.json). Use `parallel` when tasks finish and the next phase begins.
3. Short direct links require two or three paths, aligned endpoints, separated ports, clear space, a vertical gap of 28–64 units and horizontal offsets of at most nine times the gap and at most 300 units. Aligned centers remain vertical. Use orthogonal routing around frames, lanes, boundaries, obstacles or tight spaces. Routing is deterministic. Sequence messages, side paths and loops always use horizontal or vertical lines.
4. For a single dependency prefer a direct path, then a short unobstructed route with few turns. If needed, set `route` to `hv`, `vh`, `hvh`, `vhv` (horizontal h, vertical v) or an outer `left`, `right`, `top` or `bottom` route. Resolve overlaps or crowded tips by changing column order, adding space or sharing a rail. Preview crossings and labels.

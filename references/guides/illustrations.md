# Structures and layered schematics

Use the same `filename`, `title`, `desc`, [theme, legend and note](presentation.md) options as a flow. Leave geometry to the renderer.

## Structure

Copy the [login server](../examples/structure/server_login_structure.json). Use `"type":"structure"` and an ordered `parts` array. Put an external user beside the system. Place owned components inside its `parts`. Nest at most three container levels.

- A leaf takes a title and optional detail, color or module, dashes and badges as in a flow box.
- A container takes a title, optional color or module and another nonempty `parts` list. Set `style` on each container. Use `solid` for a filled boundary (default), `dashed` for a logical grouping or `shaded` for a fill without a border. Use `none` to retain the heading only when no visible boundary is needed.
- At the root or inside a container, `axis` is `row` by default. Choose `column` for vertical stacks. Set `connected` to true only for a directed chain among those siblings. The default draws containment alone. An incoming external arrow stops at the container edge. Internal arrows are independent.
- For many crossing dependencies use a [grid](grid.md). For the chronological exchange use a [sequence](sequence.md).

## Schematic

Copy the [water heater](../examples/schematic/water_heater_section.json). Use `"type":"schematic"` for a layered cross section. This template represents relative order and direction without implying measured thickness or scale.

- List `layers` from top to bottom. Each accepts a physical `color` and optional `label`. Physical fills retain their meaning in dark mode.
- Optional `ports` lists up to two top connections from left to right. Each takes `direction` (`in` or `out`), a one-based destination or source `layer`, and optional `label` and `color`.
- Optional `movement` takes `direction` (`up` or `down`), `label` and optional `color`. Optional `base` takes `label` and a boolean `heat` for a heat source.
- Supply at least one label. Keep each short. The renderer orders labels vertically on the right and reserves space for wrapped text. Verify that each dot points to the intended part. Use another view for objects that do not fit this cross section.

# Modules, legends and annotations

Both diagram types support the following top-level options. Choose meaningful categories from `white`, `gray`, `teal`, `purple`, `coral` and `red`.

- Define roles with `"modules":{"io":{"color":"gray","label":"Input and execution"},"review":{"color":"purple","label":"Review model"}}`. On a node, actor, local action or example card, use `"module":"review"` and omit `color`. The renderer centers the legend in definition order. Reuse the same mapping across related diagrams and omit unused roles.
- Hide it with `"legend":false` or customize it with `"legend":[{"color":"teal","label":"Local work"},{"color":"purple","line":true,"dashed":true,"label":"Counter feedback"}]`. Long legends wrap. Set a node's `dashed` to true to outline an advisory path.
- Use `"line":{"color":"purple","dashed":true,"arrow":true}` for a dashed purple arrow. Set `arrow` to false for an association. Define line styles separately from module colors. Prefer solid gray for the main execution path so optional work remains distinguishable.
- Use `note` for a diagram-wide annotation. The `footer` array accepts sentences, titled card rows and independent subprocesses. The legend comes last. An example row is `{"title":"Two settings","cards":[{"title":"A","detail":"Parameter 0.1"},{"title":"B","detail":"Parameter 0.2"}]}`. No connectors appear between cards. See [feedback and examples](../examples/flow/safe_cam_merge_feedback_flow.json).
- In `footer`, `{"panel":"Validation","steps":[{"title":"Sample"},{"title":"Review"}]}` connects only its internal steps. Put the panel in `steps` when it is part of the main process.

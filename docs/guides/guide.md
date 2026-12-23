# Clear Diagrams guide

English | [简体中文](guide_CN.md) · [Home](../../README.md) · [Agent installation](../../INSTALL.md)

[Installation](#installation) · [Example prompts](#example-prompts) · [Rendering](#rendering) · [Planning](#planning-the-content) · [Layout](#layout-and-visual-cues) · [Editing](#editing-and-exporting) · [Review](#review)

## Installation

Use Bash and Python 3.9+. Downloads also require `curl`. The installer copies the skill instructions, renderer, references, example plans and license. It leaves PNG dependencies and shell configuration alone.

### Interactive menu

Run `bash install.sh` at the repository root or use the [online command](../../README.md#install). Choose targets by number or name. Separate multiple choices with spaces or commas, such as `2,3`. Choose `1` for your user account or `2` for the current project. Pressing Enter twice selects `shared` and `user`. Select `custom` alone to enter a skills directory. The menu reads from the terminal even when the script is piped into Bash. Agents and CI jobs without a terminal must pass a target explicitly.

### Command options

Use the command that fits your setup. Replace example paths with real directories.

```bash
bash install.sh --list
bash install.sh --help
bash install.sh --harness codex,claude --scope user --dry-run
bash install.sh --harness codex,claude --scope user
bash install.sh --harness shared --project "/path/to/project"
bash install.sh --skills-dir "/path/to/skills" --source .
```

- Pass a comma-separated list to `--harness` or repeat the option. Targets that resolve to the same directory are installed once. The default scope is `user`.
- `--scope project` uses the working directory. `--project PATH` sets an existing project root and implies project scope. It conflicts with `--scope user`.
- `--skills-dir PATH` sets the parent directory directly. Use it alone or with one target. Omit the final `clear-diagrams` component.
- `--dry-run` prints paths without downloading, writing or validating source files. Use `--list` for targets and `--help` for all options.

### Destinations

The installer creates `clear-diagrams/` under the parent shown here. A configured environment variable overrides the default user path. Project paths are relative to the project root. Choose a directory your agent scans and avoid loading the same skill twice.

| Target | User default | User override | Project |
| --- | --- | --- | --- |
| `shared` | `~/.agents/skills` | — | `.agents/skills` |
| `claude` | `~/.claude/skills` | `$CLAUDE_CONFIG_DIR/skills` | `.claude/skills` |
| `codex` | `~/.codex/skills` | `$CODEX_HOME/skills` | `.codex/skills` |
| `pi` | `~/.pi/agent/skills` | `$PI_CODING_AGENT_DIR/skills` | `.pi/skills` |
| `ohmypi` | `~/.omp/agent/skills` | — | `.omp/skills` |
| `antigravity` | `~/.gemini/config/skills` | — | `.agents/skills` |
| `cursor` | `~/.cursor/skills` | — | `.cursor/skills` |
| `deepseek` | `~/.dsh/skills` | `$DSH_HOME/skills` | `.dsh/skills` |
| `gemini` | `~/.gemini/skills` | — | `.gemini/skills` |
| `opencode` | `~/.config/opencode/skills` | `$XDG_CONFIG_HOME/opencode/skills` | `.opencode/skills` |

### Source and version

When `SKILL.md` is next to the script, the installer uses that checkout. A piped or standalone script downloads GitHub's `main` by default. Use `--source PATH` for an offline checkout or `--ref REF` to download a branch, tag or commit. The two flags are mutually exclusive.

To pin both the script and the skill, run these commands in a fresh temporary directory and replace `main` with a full commit hash that includes the installer.

```bash
ref=main
curl -fsSL "https://raw.githubusercontent.com/yjrszcq/clear-diagrams/$ref/install.sh" -o install-clear-diagrams.sh &&
  bash install-clear-diagrams.sh --harness codex --ref "$ref"
```

### Updates and recovery

Rerun the command for the same destination from the new version. Identical files are skipped. For changes, the script checks a staged copy, moves the old directory including local edits under `${XDG_STATE_HOME:-$HOME/.local/state}/clear-diagrams-installer/backups/` and prints its location. Reapply any local edits you want to keep. If activation fails, the script attempts to restore the old directory. Each target is handled independently.

The installer stops on a symlink destination, a Git checkout or an unrelated nonempty directory. Inspect the path and its contents before retrying. Reload skills or restart your agent after installation. See [agent installation](../../INSTALL.md) for verification, manual installation and recovery.

## One requirement, two questions

> A user requests an export on the reports page. The service rejects unauthorized requests. Otherwise it creates a job, returns its ID and dispatches it to a worker. The page polls by ID. The worker reports the result to the service. The page shows a link on success or the reason for failure.

**A job ID can arrive before the file is ready.** The right place to explain this depends on the reader's question.

### Flowchart · When can I download the report?

Two decisions change the outcome. Denied access means no job was created. A generation error means a job exists but has no downloadable file. Labeling both as “Export failed” would hide where to look for the problem.

![Permission, acceptance, generation and download](../images/report_export_workflow_en.svg)

[Editable flowchart JSON](../../references/examples/flow/report_export_workflow_en.json)

### Sequence diagram · How does the page learn the file is ready?

In this successful run the first poll returns a pending status and the second returns a link. The worker reports completion to the service. The page learns about it through a separate request. The number of polls depends on processing time.

![Messages between the reports page, export service and worker](../images/report_export_polling_sequence_en.svg)

[Editable sequence JSON](../../references/examples/sequence/report_export_polling_sequence_en.json)

## Example prompts

These prompts use Codex syntax. In other agents, invoke `clear-diagrams` using that agent's skill mechanism.

**Explain an algorithm**

> Use $clear-diagrams to explain this algorithm to a newcomer. Show what stays fixed, what changes each iteration and when the loop exits. Preserve the original stopping condition.

**Trace one interaction**

> Use $clear-diagrams to show a successful report export. The first poll returns pending and the second succeeds. Distinguish job acceptance, file completion and the page learning the result.

**Review a plan first**

> Use $clear-diagrams to plan this requirement before drawing. List the reader's question, main path, branch outcomes and details you would combine. Give a counterexample that could expose a misleading simplification.

## Rendering

Run these examples from the repository root. Python 3.9+ and its standard library suffice for SVG and source export. For PNG, use Node.js with sharp, rsvg-convert or CairoSVG. Install a font covering the text, especially for Chinese examples.

```sh
# Export an SVG
python3 scripts/render.py references/examples/flow/report_export_workflow_en.json --formats svg --out-dir outputs

# Export SVG, 2× PNG, JSON and Python source
python3 scripts/render.py references/examples/sequence/report_export_polling_sequence_en.json --out-dir outputs

# Export only a 3× PNG
python3 scripts/render.py references/examples/flow/kmeans.json --formats png --scale 3 --out-dir outputs
```

When opened directly, SVG files scale to fit the window and stay centered without stretching. The `viewBox` defines the diagram’s aspect ratio and the base size for PNG export.

Use `--formats svg,source` to export SVG, JSON and Python without a PNG converter. The default is `svg,png,source`. Set `--scale` to a positive integer for PNG resolution (default 2). Without `--out-dir`, the files go next to the plan. To write a single file, pass a path ending in `.svg` or `.png` after the plan instead of using `--out-dir`.

Set `theme` in the JSON plan to `auto` (default), `light` or `dark`. SVG is transparent and follows the viewer’s theme by default. PNG defaults to light colors on white. Set `"background":"dark"` to use dark paper in both formats or `"background":"transparent"` to preserve PNG transparency too. See [colors and themes](../../references/guides/presentation.md).

### Five editable examples

| Question | Plan | Layout |
| --- | --- | --- |
| What happens next? | [Four steps](../../references/examples/flow/diagram_design_steps.json) | Two to four short steps share a row. Long labels can trigger a column. |
| What needs another check? | [Data review](../../references/examples/flow/data_quality_check.json) | Keep a local retry beside the question. Draw an explicit loop when its target matters. |
| What belongs to the server? | [Structure](../../references/examples/structure/server_login_structure.json) | Nest components in `parts`. Set `connected` per container only when the parts interact. |
| Where does the water go? | [Layered section](../../references/examples/schematic/water_heater_section.json) | Add layers, ports and movement. Leaders connect labels on one side. |
| Who receives the result? | [Login sequence](../../references/examples/sequence/user_login_sequence.json) | Label every message. Use solid requests and dashed replies. |

Aim for three or four participants and up to eight messages per scene. Preserve critical exchanges. Split longer scenarios at a completed round when appropriate. See the [sequence](../../references/guides/sequence.md) and [illustration](../../references/guides/illustrations.md) guides.

Browse `references/examples/flow/` for main paths and branches, `grid/` for grids and lanes, and `sequence/` for interactions. Copy a similar plan and edit its `filename`, title, nodes and relationships. The renderer reads structured JSON. The agent interprets the source material and decides what belongs in the plan.

## Planning the content

Write the reader’s question and a one-sentence answer. Try removing a step. Merge or omit it if readers can still explain each essential change, decision and outcome. Use parallel wording for related actions. Give a new reader ten seconds to identify the main path.

Start with the question the reader should be able to answer. The [planning reference](../../references/guides/planning.md) gives detailed criteria and worked examples.

| Step | Decision | Report export example |
| --- | --- | --- |
| 1. Define the question | Who is reading, what will they do and where does the scenario end? | A user needs to know when to download. A developer needs to trace how the page gets the link. |
| 2. Recover the facts | Who acts, under which condition, and what changes? | Acceptance gives the user a job ID. |
| 3. Pick essential details | What can be combined without hiding a distinct state? | Combine creation and ID return in the flowchart. Keep completion separate. |
| 4. Map relationships | Identify order, exclusive choices, parallel work, independent inputs, loops and comparisons. | Denial ends the request early. Polling can repeat. |
| 5. Write labels | Can readers follow titles alone? What does the subtitle add? | “Create job and return ID” with “The file is still pending.” |
| 6. Test a counterexample | Change one condition and compare the result with the source. | A failed job with a valid ID must never show a download link. |

### Choosing the level of detail

- **Overview.** Preserve key states, decisions and outcomes. [DBSCAN](../../references/examples/flow/density.json) keeps the outer point-selection loop and summarizes queue processing as expanding the cluster until the queue is empty.
- **Explanation.** Show what changes at each step. [K-means](../../references/examples/flow/kmeans.json) first holds centers fixed while changing assignments, then holds assignments fixed while updating centers.
- **Implementation or debugging.** Expand the specific mechanism the reader must reproduce. When diagnosing duplicate submissions, distinguish polling an existing job from creating another and preserve actual retry conditions.
- **Missing facts.** Mark illustrative scenarios as examples. Keep unknown thresholds, APIs, retry counts and fallbacks unspecified.

## Layout and visual cues

| Relationship | Visual treatment | Editable plans |
| --- | --- | --- |
| Decisions, exceptions, revision and merge | Follow the main path downward and route loops outside | [Publication review](../../references/examples/flow/flow.json) |
| Long sequences of steps | Compare a single column with wrapping and avoid a lonely last row | [Library digitization](../../references/examples/flow/library_digitization_workflow.json) |
| Parallel work | Split from one trunk and rejoin with one exit arrow | [Parallel checks](../../references/examples/grid/document_review_parallel_checks.json) |
| Comparisons or independent inputs | Use `comparison` or `inputs` so the renderer can use diagonals when space permits | [Search methods](../../references/examples/flow/document_search_method_comparison.json) · [Three inputs](../../references/examples/grid/document_revision_source_inputs.json) |
| Modules and secondary paths | Use consistent module colors, an automatic legend and dashed side paths | [Request review](../../references/examples/grid/agent_request_review_modules.json) |
| Roles, phases and trust domains | Use lanes, phase dividers and labeled boundaries | [Offline and online](../../references/examples/grid/document_search_offline_online_workflow.json) · [Trust boundaries](../../references/examples/flow/prompt_sanitization_boundary_flow.json) |
| Local processes and numbers | Use titled horizontal subprocesses, feedback lines and separate worked examples | [Quality checks](../../references/examples/flow/manuscript_quality_review_pipeline.json) · [Counter feedback](../../references/examples/flow/safe_cam_merge_feedback_flow.json) |

In a sequence diagram, actor colors show responsibility and background groups show which interactions belong together. Choose [no grouping](../../references/examples/sequence/manuscript_proof_approval_sequence.json) for a short exchange, a [dashed frame](../../references/examples/sequence/sequence.json) for a loop or [gray sections](../../references/examples/sequence/editorial_parallel_review_sequence.json) for multiple rounds. Preserve message order and conditions when changing styles.

For serial steps, the default `auto` compares layouts. In a wrapped layout, if color changes coincide exactly with row breaks, each phase starts on the left. Choose `"layout":"row-major"` for left-to-right rows or `"layout":"snake"` for a continuous chain that turns at each row end. Branches and loops keep their routing.

Grid groups, structure containers and sequence `group` events accept `style` values of `solid`, `dashed`, `shaded` or `none`. With `none`, only structure containers retain their headings. Set `group_style` to change the sequence default. To explain a special path alongside module colors, add `"line_legend":[{"color":"gray","dashed":true,"label":"Advisory only"}]`.

### Corner badges

A check can apply to several stages, and a stage can require multiple checks. Add `"badges":[1,2]` to a rectangular node to place two circles in that order along its top-right edge. In this example the typeset proof needs both checks. The numbers refer to the cards below.

![Single and paired badges with a circular legend](../images/manuscript_review_badges_en.svg)

[Editable JSON](../../references/examples/flow/manuscript_review_badges_en.json) · [Badge options](../../references/guides/presentation.md#corner-badges)

Wide IDs use a capsule to keep text at 12 px. Badges default to purple. Override the color with `"badge_color":"teal"`. Add `{"badge":true,"color":"purple","label":"Check ID"}` to a custom legend for a matching circle. Sequence actors and local actions also support badges. Messages retain their own chronological numbering.

## Editing and exporting

Use a shared lowercase English stem that names the subject, process and purpose. The English flowchart example uses `report_export_workflow_en`.

| File | Purpose |
| --- | --- |
| `report_export_workflow_en.svg` | Scalable drawing with editable text and shapes |
| `report_export_workflow_en.png` | Documents, presentations and messages |
| `report_export_workflow_en.json` | Editable steps, conditions, roles and wording |
| `report_export_workflow_en.py` | Standalone renderer for redrawing or changing layout behavior |

Keep the matching JSON and Python files together. After editing the JSON, run `python3 report_export_workflow_en.py` in that directory without installing the skill. Append `--formats svg` for SVG alone.

With `--out-dir`, identical outputs are reused and changed sets get suffixes such as `_v2` and `_v3`. An explicit single output path is written directly. Save edits in the plan for future renders. Manual SVG changes do not flow back into JSON.

## Review

Give the figure a short `title` and explain key decisions and outcomes in `desc` without relying on color. Run `--check` for a JSON report without writing files. Missing descriptions trigger a warning. Failed checks return a nonzero exit code. With automatic themes, the check targets at least 4.5∶1 text contrast on both light and dark backgrounds.

```bash
python3 scripts/render.py references/examples/flow/kmeans.json --check --width-mm 170 --min-pt 8
```

This example tests an 8 pt minimum at 170 mm. Use the publisher’s values or omit both print options for screens. Increasing PNG resolution leaves type size unchanged at a fixed print width. Set `"theme":"grayscale"` on a copy of the plan and review labels, line patterns and the caption at publication size. Contrast checks use reference backgrounds for transparent figures. Check the actual background after embedding.

The renderer checks fields, references, text bounds and some routing conflicts. Check the source facts and the final images yourself.

1. Can a new reader follow the titles alone and tell the key states apart?
2. Trace success, failure, skipped and repeated paths. Do the outcomes match the source? When does the recipient learn the result?
3. Inspect SVG and PNG at their intended sizes. Look for clipped text, ambiguous lines, inconsistent module colors and excess whitespace.

To adjust agent behavior, start with [SKILL.md](../../SKILL.md) and the [planning reference](../../references/guides/planning.md). For geometry or export behavior, see [scripts/render.py](../../scripts/render.py).

## License

Clear Diagrams uses the [MIT License](../../LICENSE).

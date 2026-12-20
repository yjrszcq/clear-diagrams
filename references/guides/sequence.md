# Sequence diagram plans

Copy [the revision example](../examples/sequence/sequence.json) for a loop, or use the [English](../examples/sequence/report_export_polling_sequence_en.json) or [Chinese](../examples/sequence/report_export_polling_sequence.json) report export example for a single exchange.

Set `type` to `sequence` and supply a [filename](../../SKILL.md#file-naming), `title`, `actors` and `events`. Rewrite the filename for this scenario, for example `manuscript_revision_sequence.svg`. The title and optional `desc` support assistive readers. Put visible assumptions in `note` below the diagram.

List at least two actors in left-to-right order. Each requires a unique `id` and a `title`. Add `detail` for a responsibility and `color` for a role. Available colors are `white`, `gray`, `purple`, `teal`, `coral` and `red`. Local actions inherit actor colors by default.

Order `events` by time. Use one form per event.

| Meaning | JSON |
| --- | --- |
| Request | `{"from":"app","to":"service","text":"Request order details"}` |
| Response | `{"from":"service","to":"app","text":"Return order details","reply":true}` |
| Local action | `{"at":"service","title":"Read order","detail":"Look up by ID"}` |
| Phase heading | `{"phase":"Confirm order"}` |
| Framed loop | `{"frame":"Repeat until the list is empty","events":[{"at":"service","title":"Check next item"}]}` |

## Grouping

Choose the treatment by interaction scope. Keep actors, conditions and message order intact.

- **Plain background.** For a short continuous request write events directly. See [proof approval](../examples/sequence/manuscript_proof_approval_sequence.json).
- **Dashed frame.** For a local loop, retry, optional interaction or other bounded fragment use `"group_style":"dashed"`. Name its scope or exit condition. See [revision loop](../examples/sequence/sequence.json).
- **Gray bands.** For successive phases or rounds use `"group_style":"gray"`. Each group has a centered title and pale background separated by whitespace. See [parallel review](../examples/sequence/editorial_parallel_review_sequence.json).

A group looks like `{"group":"Round 1 · Check source","events":[{"at":"service","title":"Check source"}]}`. The top-level `group_style` accepts `dashed`, `gray` and `none`. The last hides titles and frames while retaining events. Move critical conditions into messages, a `caption` or a `note` before hiding titles. Override a group with its own `style`. The older `frame` and `band` forms explicitly select dashed and gray treatments.

## Complex interactions

- Use actor IDs for `from`, `to` and `at`. Top-level `numbered` defaults to true for messages only. Use false to disable numbering or `"all"` to include sequential local actions.
- Use `{"parallel":[{"at":"a","title":"Check text"},{"at":"b","title":"Check images"}]}` for independent simultaneous local work. On a message, `"alongside":{"at":"c","title":"Wait for result"}` uses a spare column outside its span. Require evidence of concurrency.
- Use `{"end":"service"}` to end a lifeline early. A finished actor must have no later interactions. Use `{"caption":"Both parties confirmed"}` for an annotation and `line` to style an individual arrow.
- Keep messages horizontal and time moving downward. Put frequent correspondents next to each other. Write actions and objects on arrows and put long fields in local boxes or notes. Long sequences tighten vertical gaps automatically. If necessary, split at complete rounds and keep actor order consistent.

# Install Clear Diagrams for an agent

[Home](README.md) · [Paths and flags](docs/guides/guide.md#installation)

Use these steps when the user asks you to install or update [clear-diagrams](https://github.com/yjrszcq/clear-diagrams). Work within the requested scope. An installation does not require changing shell profiles, global agent settings, or the user's project files outside the chosen skills directory.

## 1. Resolve the destination

Use the requested target and scope. If omitted, choose `shared` and `user` independently. The default destination is `~/.agents/skills/clear-diagrams/`. Always pass the target explicitly in unattended sessions.

- For a specific agent, check the [destination table](docs/guides/guide.md#destinations) and any configured home. If it uses another directory, pass the actual parent with `--skills-dir`. If the user supplied the full path ending in `clear-diagrams/`, strip that final component once.
- For project scope pass `--project` with the actual project root. If the intended project is unclear, resolve it before installing. Do not use a temporary checkout as the project by accident.
- Look for an existing copy or symlink at the selected path. Avoid multiple discoveries of the same skill. If versions conflict, preserve the user's edits and confirm which copy to update. The installer refuses symlinks, Git checkouts and unrelated nonempty directories.

## 2. Obtain and inspect the source

Use a supplied local checkout when available. Otherwise, for a source you can review before running, clone into a fresh temporary directory.

```bash
checkout="$(mktemp -d)"
git clone --depth 1 https://github.com/yjrszcq/clear-diagrams.git "$checkout/clear-diagrams"
cd "$checkout/clear-diagrams"
```

Honor any requested revision. For a specified commit, use a checkout that contains it and verify `git rev-parse HEAD` before installing. Review [install.sh](install.sh), [SKILL.md](SKILL.md) and [scripts/render.py](scripts/render.py). Check Bash and Python 3.9+ with `bash --version` and `python3 --version`. The renderer can produce SVG without installing packages. Check [PNG dependencies](docs/guides/guide.md#rendering) only when needed.

## 3. Preview and install

From the inspected root, substitute the chosen target in both commands. Check the printed destination before applying.

```bash
bash install.sh --source . --harness shared --scope user --dry-run
bash install.sh --source . --harness shared --scope user
```

Use one of these alternatives when requested.

```bash
bash install.sh --source . --harness codex --scope user
bash install.sh --source . --harness claude,cursor --project "/path/to/project"
bash install.sh --source . --harness custom --skills-dir "/path/to/skills"
```

An explicit `--source` works offline. For a remote run without Git, download and review the installer before executing it. Use the same revision in the URL and `--ref` to pin both. See [installation options](docs/guides/guide.md#installation). If a file or download fails validation, stop and report the failure.

If Bash is unavailable, stage a copy of `SKILL.md`, `LICENSE`, `scripts/render.py`, and the complete `references/guides/` and `references/examples/` trees, preserving relative paths. Back up an existing installation outside skill discovery before replacing it. Do not copy the repository metadata, docs, tests or generated outputs.

## 4. Verify and report

Use the actual directory printed by the installer. The following commands verify the default shared installation and render one diagram of each kind in a temporary folder.

```bash
skill="$HOME/.agents/skills/clear-diagrams"
check_dir="$(mktemp -d)"
grep -x 'name: clear-diagrams' "$skill/SKILL.md" || exit 1
grep -x 'license: MIT' "$skill/SKILL.md" || exit 1
test -s "$skill/scripts/render.py" && test -s "$skill/LICENSE" || exit 1
for plan in flow/report_export_workflow sequence/report_export_polling_sequence; do
  python3 "$skill/scripts/render.py" "$skill/references/examples/$plan.json" --formats svg --out-dir "$check_dir" || exit 1
  test -s "$check_dir/${plan#*/}.svg" || exit 1
done
```

Verify each requested target. Reload skills if supported and check discovery if the agent exposes a skills list. Report the destination, whether the package changed, any printed backup path, rendering checks and whether discovery is confirmed or a reload is pending. File verification alone cannot confirm discovery.

## Updates and recovery

Rerun from the desired source with the same target. Identical installations are reused. For changes, the installer stages and checks the replacement and prints the path of the previous version under `${XDG_STATE_HOME:-$HOME/.local/state}/clear-diagrams-installer/backups/`. Activation failures trigger an attempt to restore the old directory. Earlier successful destinations are independent.

For manual recovery, move the current copy outside the agent's discovery paths, then move the printed backup directory back to the original destination and rerun the checks. Retain both copies until verification succeeds.

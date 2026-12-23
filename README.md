# Clear Diagrams

English | [简体中文](README_CN.md)

Turn requirements, papers, code, or an existing diagram into a flowchart, sequence diagram, system structure or annotated cross section. The agent plans the content. A Python renderer handles layout, labels, connectors, and export to SVG, PNG, editable JSON, and reusable Python code.

## Install

Use Bash and Python 3.9+. Remote installation also requires `curl`. See [PNG requirements](docs/guides/guide.md#rendering).

**Interactive** · Choose one or more agents and a user or project installation.

```bash
curl -fsSL https://raw.githubusercontent.com/yjrszcq/clear-diagrams/main/install.sh | bash
```

**With options** · Install for your Codex user profile.

```bash
curl -fsSL https://raw.githubusercontent.com/yjrszcq/clear-diagrams/main/install.sh | bash -s -- --harness codex --scope user
```

From a local checkout, run `bash install.sh` for the menu or `bash install.sh --harness codex --scope user` for the same target. See [other targets and paths](docs/guides/guide.md#installation).

**Ask your agent** · Send this prompt. The default is `~/.agents/skills/clear-diagrams/`.

```text
Install https://github.com/yjrszcq/clear-diagrams following INSTALL.md in that repository.
```

## Use

Reload skills or restart the agent, then try this in Codex.

```text
Use $clear-diagrams to draw the report export workflow. Show when the user
gets a job ID, when the file becomes available, and what happens on failure.
```

[Usage guide and examples](docs/guides/guide.md) · [Agent installation](INSTALL.md) · [Skill instructions](SKILL.md) · [MIT License](LICENSE)

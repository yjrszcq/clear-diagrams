#!/usr/bin/env bash
# One entry point for a checkout and for "curl ... | bash". Keep stdin free for Bash.
set -eu
command -v python3 >/dev/null || { echo "Python 3.9+ is required." >&2; exit 1; }
exec python3 -I -B - "${BASH_SOURCE[0]:-}" "$@" <<'PY'
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

if sys.version_info < (3, 9):
    sys.exit("Python 3.9+ is required.")

SCRIPT = sys.argv[1] if len(sys.argv)>1 else ""
NAME = "clear-diagrams"
REPO = "yjrszcq/clear-diagrams"
HOME = Path.home()


def configured(key, default):
    return Path(os.environ.get(key) or HOME / default).expanduser()


# Display name, user skills parent, project-relative skills parent.
TARGETS = {
    "shared": ("Shared", HOME / ".agents/skills", ".agents/skills"),
    "claude": ("Claude Code", configured("CLAUDE_CONFIG_DIR", ".claude") / "skills", ".claude/skills"),
    "codex": ("Codex", configured("CODEX_HOME", ".codex") / "skills", ".codex/skills"),
    "pi": ("Pi", configured("PI_CODING_AGENT_DIR", ".pi/agent") / "skills", ".pi/skills"),
    "ohmypi": ("Oh My Pi", HOME / ".omp/agent/skills", ".omp/skills"),
    "antigravity": ("Antigravity", HOME / ".gemini/config/skills", ".agents/skills"),
    "cursor": ("Cursor", HOME / ".cursor/skills", ".cursor/skills"),
    "deepseek": ("DeepSeek Harness", configured("DSH_HOME", ".dsh") / "skills", ".dsh/skills"),
    "gemini": ("Gemini CLI", HOME / ".gemini/skills", ".gemini/skills"),
    "opencode": ("OpenCode", configured("XDG_CONFIG_HOME", ".config") / "opencode/skills", ".opencode/skills"),
    "custom": ("Custom directory", None, None),
}
ALIASES = {"claudecode":"claude", "claude-code":"claude", "omp":"ohmypi", "oh-my-pi":"ohmypi",
           "deepseekharness":"deepseek", "deepseek-harness":"deepseek", "dsh":"deepseek",
           "geminicli":"gemini", "gemini-cli":"gemini"}
REQUIRED = {"SKILL.md", "LICENSE", "scripts/render.py"}
REQUIRED_REFERENCES = {
    "guides/planning.md", "guides/flow.md", "guides/grid.md",
    "guides/presentation.md", "guides/sequence.md",
    "examples/flow/report_export_workflow.json",
    "examples/sequence/report_export_polling_sequence.json",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def menu():
    return "\n".join(f"{i:2}) {k:<12} {v[0]}" for i, (k, v) in enumerate(TARGETS.items(), 1))


def select(values, interactive=False):
    names = []
    for value in values:
        for entry in value.split(","):
            key = entry.strip().lower()
            if interactive and key.isdecimal() and 1 <= int(key) <= len(TARGETS):
                key = list(TARGETS)[int(key)-1]
            key = ALIASES.get(key, key)
            require(key in TARGETS, f"Unknown harness {entry!r}. See --list.")
            if key not in names:
                names.append(key)
    return names


def prompt(args):
    try:
        tty = open("/dev/tty", "r")
    except OSError:
        raise ValueError("No terminal. Pass --harness shared --scope user or another target.")
    with tty:
        screen = sys.stderr
        def ask(question, default=""):
            print(question, file=screen, end="", flush=True)
            line = tty.readline()
            require(line, "Installation cancelled.")
            return line.strip() or default

        print("Clear Diagrams · 图序\n" + menu(), file=screen)
        answer = ask("Targets / 选择目标 (numbers or names) [1]: ", "1")
        names = select(answer.replace(",", " ").split(), True)
        require(names, "Select an installation target.")
        if names == ["custom"]:
            args.skills_dir = ask("Skills parent directory / 技能父目录: ")
        elif not args.scope:
            choice = ask("Scope / 范围  1) user  2) project [1]: ", "1")
            args.scope = {"1":"user", "2":"project"}.get(choice, choice)
        return names


def destinations(args):
    if args.project is not None:
        require(args.scope != "user", "--project conflicts with --scope user.")
        args.scope = "project"
    if args.harness:
        names = select(args.harness)
    elif args.skills_dir is not None:
        names = ["custom"]
    else:
        names = prompt(args)
    scope = args.scope or "user"
    require(scope in ("user","project"), "Invalid scope.")
    require("custom" not in names or (len(names) == 1 and args.skills_dir),
            "Use custom alone with --skills-dir PATH.")
    require(args.skills_dir is None or (len(names) == 1 and args.skills_dir.strip()),
            "--skills-dir requires one target and a nonempty path.")
    project = Path(args.project or ".").expanduser().resolve()
    if scope == "project":
        require(project.is_dir(), f"Project directory does not exist: {project}")
    result = []
    for key in names:
        _, user_path, project_path = TARGETS[key]
        if args.skills_dir:
            parent = Path(args.skills_dir).expanduser()
        else:
            parent = user_path if scope == "user" else project / project_path
            require(parent.is_absolute(), f"Expected an absolute skills directory: {parent}")
        target = parent.resolve() / NAME
        if target not in result:
            require(not any(x in target.parents or target in x.parents for x in result),
                    "Installation destinations must not overlap.")
            result.append(target)
            print(f"{key} ({'custom path' if args.skills_dir else scope}): {target}", flush=True)
    return result


def wanted(rel):
    return rel in REQUIRED or re.fullmatch(r"references/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:json|md)", rel)


def validate(files):
    # Pinned releases before the directory split store references at one level.
    legacy = "references/planning.md" in files and "references/guides/planning.md" not in files
    refs = {"references/" + (PurePosixPath(path).name if legacy else path)
            for path in REQUIRED_REFERENCES}
    for rel in sorted(REQUIRED | refs):
        require(files.get(rel), f"Missing or empty package file: {rel}")
    skill = files["SKILL.md"].decode()
    require(re.match(r"^---\s*\nname: clear-diagrams\s*\n", skill), "Unexpected skill name.")
    compile(files["scripts/render.py"], "scripts/render.py", "exec")
    for rel, data in files.items():
        if rel.endswith(".json"):
            json.loads(data)
        elif rel.endswith(".md"):
            for link in re.findall(r"\]\(([^)#]+)", data.decode()):
                if "://" not in link:
                    other = os.path.normpath(str(PurePosixPath(rel).parent / link))
                    require(other in files, f"Missing package link from {rel}: {other}")
    return files


def local_files(root):
    require(root.is_dir(), f"Source is not a directory: {root}")
    for folder in ("references","scripts"):
        require(not (root/folder).is_symlink(), f"Unexpected symlink: {root/folder}")
    paths = REQUIRED.copy()
    for path in (root / "references").rglob("*"):
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        rel = path.relative_to(root).as_posix()
        if wanted(rel):
            paths.add(rel)
    files = {}
    for rel in sorted(paths):
        path = root / rel
        require(path.is_file() and not path.is_symlink(), f"Expected a regular file: {path}")
        files[rel] = path.read_bytes()
    return validate(files)


def download(ref):
    # Only read regular skill files. Never extract paths or links from the archive.
    require(shutil.which("curl"), "curl is required for downloads. Use --source for offline installation.")
    url = f"https://codeload.github.com/{REPO}/tar.gz/{ref}"
    files = {}
    with tempfile.TemporaryDirectory(prefix="clear-diagrams-download-") as tmp:
        archive = Path(tmp) / "source.tar.gz"
        subprocess.run(["curl","-fsSL","--retry","2","--connect-timeout","15","--max-time","180",
                        "-o",str(archive),url], check=True)
        with tarfile.open(archive,"r:gz") as tar:
            root = None
            for entry in tar:
                prefix, _, rel = entry.name.partition("/")
                if not wanted(rel):
                    continue
                root = root or prefix
                require(prefix == root and prefix.startswith(NAME+"-") and entry.isfile()
                        and rel not in files, f"Unexpected archive entry: {entry.name}")
                files[rel] = tar.extractfile(entry).read()
    return validate(files)


def matches(root, files):
    if not root.is_dir():
        return False
    directories = {parent.as_posix() for name in files for parent in PurePosixPath(name).parents}
    found = set()
    for p in root.rglob("*"):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            return False
        if p.is_dir():
            if rel not in directories:
                return False
        elif rel in files and p.is_file() and p.read_bytes() == files[rel]:
            found.add(rel)
        else:
            return False
    return found == set(files)


def install(target, files, state):
    if matches(target, files):
        print(f"Already up to date: {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    # Stage on the destination filesystem. Preserve the previous directory outside discovery.
    with tempfile.TemporaryDirectory(prefix=".clear-diagrams-", dir=target.parent) as tmp:
        stage = Path(tmp) / "new"
        for rel, data in files.items():
            path = stage / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        require(matches(stage, files), f"Staging failed: {stage}")
        backup = None
        if target.exists():
            state.mkdir(parents=True, exist_ok=True)
            backup = Path(tempfile.mkdtemp(prefix="previous-", dir=state)) / NAME
            shutil.move(str(target), str(backup))
            print(f"Backup: {backup}", flush=True)
        try:
            stage.rename(target)
            require(matches(target, files), f"Installed files differ: {target}")
        except BaseException:
            if backup is not None:
                if target.exists():
                    target.rename(stage)
                shutil.move(str(backup), str(target))
                print(f"Restored: {target}", file=sys.stderr)
            raise
    print(f"Installed: {target}")


def main():
    cli = argparse.ArgumentParser(prog="bash install.sh", allow_abbrev=False,
        description="Install Clear Diagrams. Omit --harness to use the terminal menu.")
    cli.add_argument("--harness", action="append", metavar="NAME[,NAME...]", help="repeatable, see --list")
    cli.add_argument("--scope", choices=["user","project"], help="default: user")
    cli.add_argument("--project", metavar="PATH", help="project root, implies --scope project")
    cli.add_argument("--skills-dir", metavar="PATH", help="override the skills parent directory")
    src = cli.add_mutually_exclusive_group()
    src.add_argument("--source", metavar="PATH", help="install from a local checkout")
    src.add_argument("--ref", help="download a GitHub branch, tag or commit (default: main)")
    cli.add_argument("--dry-run",action="store_true",help="show destinations without downloading or writing")
    cli.add_argument("--list",action="store_true",help="list supported harnesses")
    args = cli.parse_args(sys.argv[2:])
    if args.list:
        print(menu())
        return
    require(all(v is None or v.strip() for v in (args.project,args.source,args.ref,args.skills_dir)),
            "Empty option value.")
    if args.ref:
        require(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*",args.ref)
                and ".." not in args.ref and "//" not in args.ref, "Invalid Git ref.")
    paths = destinations(args)
    if args.dry_run:
        return
    source = Path(args.source).expanduser().resolve() if args.source else None
    if SCRIPT and not source and not args.ref:
        checkout = Path(SCRIPT).resolve().parent
        if (checkout/"SKILL.md").is_file():
            source = checkout
    state = configured("XDG_STATE_HOME",".local/state").resolve() / "clear-diagrams-installer/backups"
    for target in paths:
        require(not target.is_symlink() and not (target/".git").exists(),
                f"Refusing to replace a symlink or Git checkout: {target}")
        require(not source or (target != source and target not in source.parents),
                f"Source is inside the target: {target}")
        require(target not in state.parents, "Backup location is inside the target.")
        if target.exists():
            require(target.is_dir() and (not any(target.iterdir()) or
                    ((target/"SKILL.md").is_file() and not (target/"SKILL.md").is_symlink()
                     and re.search(rb"(?m)^name: clear-diagrams\s*$",(target/"SKILL.md").read_bytes()))),
                    f"Unrecognized existing directory: {target}")
    files = local_files(source) if source else download(args.ref or "main")
    for target in paths:
        install(target, files, state)
    print("Reload your agent's skills, then try clear-diagrams.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, SyntaxError, tarfile.TarError, subprocess.CalledProcessError) as error:
        sys.exit(f"Installation failed: {error}")
    except KeyboardInterrupt:
        sys.exit(130)
PY

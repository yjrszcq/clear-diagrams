"""Exercise the local installer and a simulated GitHub archive without network access."""
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "install.sh"


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="clear diagrams ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = dict(HOME=str(self.home), PATH=os.environ["PATH"], LC_ALL="C")
        self.target = self.home / ".agents/skills/clear-diagrams"

    def call(self, *args, pipe=False, fail=False):
        cmd = ["bash", "-s", "--"] if pipe else ["bash", str(SCRIPT)]
        result = subprocess.run(cmd + list(args), env=self.env, cwd=self.home,
                                input=SCRIPT.read_bytes() if pipe else b"",
                                capture_output=True, start_new_session=True, timeout=20)
        self.assertEqual(bool(result.returncode), fail, result.stderr.decode())
        return result.stdout.decode() + result.stderr.decode()

    @staticmethod
    def load_installer():
        code = SCRIPT.read_text().split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        installer = {"__name__": "installer_test"}
        exec(compile(code, str(SCRIPT), "exec"), installer)
        return installer

    def test_menu_defaults_and_multiple_targets(self):
        installer = self.load_installer()
        for replies, expected in [("\n\n", ["shared (user)"]),
                                  ("2,3 codex\n2\n", ["claude (project)", "codex (project)"]),
                                  ("custom\n./local skills\n", ["custom (custom path)"])]:
            output = io.StringIO()
            with patch("builtins.open", return_value=io.StringIO(replies)) as tty, \
                 patch("sys.argv", ["-", "", "--dry-run"]), \
                 patch("sys.stdout", output), patch("sys.stderr", io.StringIO()):
                installer["main"]()
                tty.assert_called_with("/dev/tty", "r")
            self.assertEqual([line.split(": ")[0] for line in output.getvalue().splitlines()], expected)

    def test_targets_and_dry_run(self):
        self.env["CODEX_HOME"] = str(self.home / "profile")
        shown = self.call("--harness", "codex,shared", "--harness", "codex", "--dry-run", pipe=True)
        self.assertIn(str(self.target), shown)
        self.assertEqual(shown.count("profile/skills/clear-diagrams"), 1)
        self.assertFalse(list(self.home.iterdir()))
        self.call("--harness", "shared,antigravity,claude-code,codex", "--project", ".")
        for folder in [".agents", ".claude", ".codex"]:
            self.assertTrue((self.home/folder/"skills/clear-diagrams/SKILL.md").exists())
        self.assertFalse((self.home / "profile").exists())

    def assert_references_installed(self, dest):
        expected = {p.relative_to(ROOT) for p in (ROOT / "references").rglob("*")
                    if p.suffix in (".md", ".json")}
        actual = {p.relative_to(dest) for p in (dest / "references").rglob("*") if p.is_file()}
        self.assertEqual(expected, actual)
        for rel in expected:
            self.assertEqual((ROOT / rel).read_bytes(), (dest / rel).read_bytes())

    def test_nested_source_symlink(self):
        source = self.home / "checkout"
        shutil.copytree(ROOT / "references", source / "references")
        (source / "references/examples/linked").symlink_to(ROOT / "references/guides")
        error = self.call("--harness", "shared", "--source", str(source), fail=True)
        self.assertIn("Unexpected symlink", error)
        self.assertFalse(self.target.exists())

    def test_package_and_repeat(self):
        self.call("--harness", "shared", "--source", str(ROOT), pipe=True)
        self.assertEqual({p.name for p in self.target.iterdir()},
                         {"SKILL.md", "LICENSE", "scripts", "references"})
        self.assert_references_installed(self.target)
        self.assertIn("license: MIT", (self.target/"SKILL.md").read_text().split("---")[1])
        self.assertIn("Already up to date", self.call("--harness", "shared"))
        self.assertFalse((self.home / ".local/state").exists())
        subprocess.run(["python3", str(self.target/"scripts/render.py"),
                        str(self.target/"references/examples/flow/kmeans.json"), "--formats", "svg",
                        "--out-dir", str(self.home)], env=self.env, check=True, capture_output=True)
        self.assertTrue((self.home / "kmeans_assignment_update_flow.svg").is_file())

    def test_update_and_backup(self):
        self.call("--harness", "shared")
        (self.target / "notes.txt").write_text("local edit")
        self.env["XDG_STATE_HOME"] = str(self.home/"state")
        output = self.call("--harness", "shared")
        backup = Path(output.split("Backup: ")[1].splitlines()[0])
        self.assertEqual((backup / "notes.txt").read_text(), "local edit")
        self.assertFalse((self.target / "notes.txt").exists())

    def test_invalid_source_does_not_replace(self):
        self.call("--harness", "shared")
        copy = self.home / "copy"
        shutil.copytree(self.target, copy)
        (copy/"references/examples/sequence/sequence.json").unlink()
        self.call("--harness", "shared", "--source", str(copy), fail=True)
        self.assertTrue((self.target/"references/examples/sequence/sequence.json").is_file())

    def test_activation_failure_restores_previous(self):
        self.call("--harness", "shared")
        note = self.target / "keep.txt"
        note.write_text("original")
        installer = self.load_installer()
        files = installer["local_files"](ROOT)
        original = Path.rename

        def fail_activation(path, dest):
            if path.name == "new" and dest == self.target:
                raise OSError("simulated activation failure")
            return original(path, dest)

        with patch.object(Path, "rename", fail_activation), self.assertRaisesRegex(OSError, "simulated"):
            installer["install"](self.target, files, self.home / "backups")
        self.assertEqual(note.read_text(), "original")
        self.assertTrue((self.target / "SKILL.md").exists())

    def test_invalid_inputs(self):
        for args in [(), ("--harness","custom"), ("--harness","shared,,codex"),
                     ("--harness","shared,codex","--skills-dir","test"),
                     ("--harness","unknown"), ("--harness","pi","--scope","user","--project","."),
                     ("--harness","shared","--ref","../test")]:
            self.call(*args, fail=True)
        self.assertFalse(list(self.home.iterdir()))

    def test_symlink(self):
        self.target.parent.mkdir(parents=True)
        self.target.symlink_to(ROOT)
        self.call("--harness", "shared", fail=True)
        self.assertTrue(self.target.is_symlink())

    def test_piped_download(self):
        archive = self.home/"bundle.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            for name in ["SKILL.md","LICENSE","scripts","references","README.md"]:
                tar.add(ROOT/name, arcname="clear-diagrams-release/"+name)
        fake = self.home/"curl"
        fake.write_text("""#!/bin/sh
while [ "$1" != "-o" ]; do shift; done
[ "$3" = "https://codeload.github.com/yjrszcq/clear-diagrams/tar.gz/release" ] || exit 2
cp "$HOME/bundle.tar.gz" "$2"
""")
        fake.chmod(0o755)
        self.env["PATH"] = str(self.home)+":"+self.env["PATH"]
        self.call("--ref","release","--skills-dir","~/custom path",pipe=True)
        dest = self.home/"custom path/clear-diagrams"
        self.assertTrue((dest/"SKILL.md").exists())
        self.assertFalse((dest/"README.md").exists())
        self.assert_references_installed(dest)


if __name__ == "__main__":
    unittest.main()

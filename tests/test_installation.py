from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from deploy import Installation, atomic_json, operate, rename_exclusive
from library import ROOT as LIBRARY_ROOT, load_release


class InstallationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="engineering-skills-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "test home"
        self.home.mkdir()
        self.codex = self.root / "codex profile"
        self.env = {**os.environ, "HOME": str(self.home), "CODEX_HOME": str(self.codex),
                    "PYTHONDONTWRITEBYTECODE": "1"}
        self.skills = self.home / ".agents" / "skills"
        self.ledger = self.skills.parent / ".codex-engineering-skills" / "manifest.json"
        self.name = "embedded-review"

    def cli(self, cmd, *options, root=ROOT, expected=0):
        result = subprocess.run([str(root / "scripts" / f"{cmd}.sh"), *options],
                                cwd=self.root, env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def install(self):
        return self.cli("install", "--skill", self.name)

    def changed_checkout(self):
        checkout = self.root / "changed checkout"
        for directory in ("scripts", "skills", "config"):
            shutil.copytree(ROOT / directory, checkout / directory, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "manifest.json", checkout / "manifest.json")
        release = json.loads((checkout / "manifest.json").read_text())
        release["version"] = "1.1.2"
        (checkout / "manifest.json").write_text(json.dumps(release), encoding="utf-8")
        entry = checkout / "skills" / self.name / "SKILL.md"
        entry.write_text(entry.read_text() + "\nRecord the exact build ID.\n", encoding="utf-8")
        return checkout

    def test_preview_profile_plus_skill_is_read_only(self):
        output = self.cli("install", "--profile", "core", "--skill", "engineering-calculators",
                          "--global-agents", "--dry-run")
        self.assertIn("planned installed embedded-review", output)
        self.assertIn("planned installed engineering-calculators", output)
        self.assertFalse((self.home / ".agents").exists())
        self.assertFalse(self.codex.exists())

    def test_help_and_selection_errors(self):
        self.assertIn("--profile", self.cli("install", "--help"))
        self.cli("install", "--skill", "../escape", expected=1)
        self.cli("install", "--profile", "missing-profile", expected=1)
        self.cli("install", "--replace-global-agents", expected=2)
        self.cli("uninstall", expected=2)
        self.assertFalse(self.skills.exists())

    def test_complete_install_is_idempotent_and_uses_installed_copies(self):
        self.cli("install", "--profile", "complete")
        baseline = self.ledger.read_bytes()
        baseline_inode = self.ledger.stat().st_ino
        self.assertEqual(len(list(self.skills.iterdir())), len(load_release()[0]["skills"]))
        self.assertFalse((self.skills / self.name).is_symlink())
        calculator = self.skills / "engineering-calculators" / "scripts" / "calculate.py"
        result = subprocess.run(
            [sys.executable, str(calculator), "adc", "--bits", "12", "--reference-v", "3.3", "--input-v", "3.3"],
            cwd=self.root, env=self.env, capture_output=True, text=True, check=True, timeout=10,
        )
        self.assertEqual(json.loads(result.stdout)["code"], 4095)
        self.cli("install")
        self.assertEqual(self.ledger.read_bytes(), baseline)
        self.assertEqual(self.ledger.stat().st_ino, baseline_inode)
        self.assertFalse(self.codex.exists())

    def test_unmanaged_collision_and_symlink_sources_are_preserved(self):
        destination = self.skills / self.name
        destination.mkdir(parents=True)
        (destination / "user").write_text("original")
        self.assertIn("unmanaged destination", self.cli("install", "--skill", self.name, expected=1))
        self.assertEqual((destination / "user").read_text(), "original")
        link = self.skills / "embedded-c-cpp"
        link.symlink_to(destination, target_is_directory=True)
        self.cli("install", "--skill", "embedded-c-cpp", expected=1)
        self.assertTrue(link.is_symlink())

    def test_symlinked_root_and_global_targets_are_rejected(self):
        external = self.root / "outside"
        external.mkdir()
        (self.home / ".agents").symlink_to(external, target_is_directory=True)
        self.cli("install", "--skill", self.name, expected=1)
        self.assertEqual(list(external.iterdir()), [])
        (self.home / ".agents").unlink()
        self.codex.mkdir()
        target = external / "instructions"
        target.write_text("keep")
        (self.codex / "AGENTS.md").symlink_to(target)
        self.cli("install", "--skill", self.name, "--global-agents", "--replace-global-agents", expected=1)
        self.assertEqual(target.read_text(), "keep")

    def test_plugin_cache_is_not_a_profile_directory(self):
        cache = self.codex / "plugins" / "cache" / "plugin"
        cache.mkdir(parents=True)
        self.env["CODEX_HOME"] = str(cache)
        self.cli("install", "--skill", self.name, "--global-agents", expected=1)
        self.assertEqual(list(cache.iterdir()), [])

    def test_parallel_deployment_is_excluded(self):
        self.install()
        with patch.dict(os.environ, self.env), Installation().locked(False):
            self.cli("uninstall", "--yes", expected=1)
            self.assertTrue((self.skills / self.name / "SKILL.md").is_file())

    def test_global_instructions_opt_in_and_backup(self):
        self.codex.mkdir()
        original = self.codex / "AGENTS.md"
        original.write_text("private custom instructions")
        override = self.codex / "AGENTS.override.md"
        override.write_text("override")
        self.install()
        self.cli("install", "--skill", self.name, "--global-agents", expected=1)
        self.assertEqual(original.read_text(), "private custom instructions")
        self.cli("install", "--skill", self.name, "--global-agents",
                 "--replace-global-agents", "--dry-run")
        self.assertEqual(len(list(self.codex.iterdir())), 2)
        output = self.cli("install", "--skill", self.name, "--global-agents", "--replace-global-agents")
        self.assertIn("AGENTS.override.md", output)
        self.assertEqual(original.read_bytes(), (ROOT / "config" / "AGENTS.md").read_bytes())
        backup, = self.codex.glob("AGENTS.md.backup-*")
        self.assertEqual(backup.read_text(), "private custom instructions")
        self.cli("install", "--skill", self.name, "--global-agents", "--replace-global-agents")
        self.assertEqual(len(list(self.codex.glob("AGENTS.md.backup-*"))), 1)
        self.cli("uninstall", "--yes")
        self.assertTrue(original.exists())
        self.assertEqual(override.read_text(), "override")

    def test_clean_update_and_drift(self):
        self.install()
        source = self.changed_checkout()
        dest = self.skills / self.name / "SKILL.md"
        old = dest.read_text()
        self.assertIn("planned updated", self.cli("update", "--dry-run", root=source))
        self.assertEqual(dest.read_text(), old)
        self.assertIn("update available", self.cli("list-skills", root=source))
        self.cli("update", root=source)
        self.assertIn("Record the exact build ID", dest.read_text())
        self.assertIn("managed 1.1.2", self.cli("list-skills", root=source))
        extra = dest.parent / "my-notes.txt"
        extra.write_text("keep")
        self.assertIn("unmanaged my-notes.txt", self.cli("update", root=source, expected=1))
        self.cli("uninstall", "--yes", root=source, expected=1)
        self.assertEqual(extra.read_text(), "keep")
        extra.unlink()
        dest.write_text("local edits")
        self.assertIn("modified SKILL.md", self.cli("uninstall", "--yes", root=source, expected=1))
        self.assertEqual(dest.read_text(), "local edits")
        dest.unlink()
        self.assertIn("missing SKILL.md", self.cli("list-skills", root=source))

    def test_safe_uninstall_keeps_unrelated_skill(self):
        self.install()
        unrelated = self.skills / "private-skill"
        unrelated.mkdir()
        (unrelated / "SKILL.md").write_text("private")
        self.cli("uninstall", "--dry-run")
        self.assertTrue((self.skills / self.name).is_dir())
        self.cli("uninstall", "--yes")
        self.cli("uninstall", "--yes")
        self.assertFalse((self.skills / self.name).exists())
        self.assertEqual((unrelated / "SKILL.md").read_text(), "private")
        self.assertEqual(json.loads(self.ledger.read_text())["skills"], {})

    def test_tampered_manifest_cannot_authorize_traversal(self):
        self.install()
        data = json.loads(self.ledger.read_text())
        records = data["skills"]
        records[self.name]["files"]["../../important"] = "a" * 64
        self.ledger.write_text(json.dumps(data))
        self.cli("uninstall", "--yes", expected=1)
        self.assertTrue((self.skills / self.name / "SKILL.md").is_file())

    def test_interrupted_transaction_blocks_mutation(self):
        self.install()
        (self.ledger.parent / "transaction-interrupted").mkdir()
        self.assertIn("Interrupted deployment", self.cli("uninstall", "--yes", expected=1))
        self.assertTrue((self.skills / self.name / "SKILL.md").is_file())

    def interrupt_at_commit(self, command, *, committed=False, root=ROOT):
        crash = """
import os
import signal
import sys
from unittest.mock import patch
sys.path.insert(0, sys.argv.pop(1))
from deploy import Installation, main
after = sys.argv.pop(1) == "after"
original = Installation.save_record

def interrupted(self, records, name, version):
    if after:
        original(self, records, name, version)
    os.kill(os.getpid(), signal.SIGKILL)

with patch.object(Installation, "save_record", interrupted):
    raise SystemExit(main())
"""
        options = ["--skill", self.name]
        if command == "uninstall":
            options.append("--yes")
        result = subprocess.run([sys.executable, "-B", "-c", crash, str(root / "scripts"),
                                 "after" if committed else "before", command, *options],
                                cwd=self.root, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, -9, result.stderr)
        transaction, = self.ledger.parent.glob("transaction-*")
        return transaction

    def test_interrupted_first_install_moves_uncommitted_copy_out_of_discovery(self):
        transaction = self.interrupt_at_commit("install")
        target = self.skills / self.name
        self.assertTrue(target.is_dir())
        self.assertIn("Recovery preview", self.cli("recover"))
        self.assertTrue(transaction.is_dir())
        self.cli("recover", "--apply")
        self.assertFalse(target.exists())
        archive, = self.ledger.parent.glob("recovered-*")
        self.assertTrue((archive / "displaced" / "SKILL.md").is_file())
        self.assertIn("No interrupted", self.cli("recover", "--apply"))
        self.install()

    def test_interrupted_update_restores_committed_bytes_after_partial_recovery(self):
        self.install()
        source = self.changed_checkout()
        target = self.skills / self.name
        prior = (target / "SKILL.md").read_bytes()
        transaction = self.interrupt_at_commit("update", root=source)
        self.assertIn("Record the exact build ID", (target / "SKILL.md").read_text())
        target.rename(transaction / "displaced")
        self.cli("recover", "--apply")
        self.assertEqual((target / "SKILL.md").read_bytes(), prior)
        self.assertIn("update available", self.cli("list-skills", root=source))

    def test_interrupted_uninstall_restores_original_and_leaves_unrelated_files(self):
        self.install()
        bystander = self.skills / "own-notes.txt"
        bystander.write_text("unrelated")
        self.interrupt_at_commit("uninstall")
        self.assertFalse((self.skills / self.name).exists())
        self.cli("recover", "--apply")
        self.assertTrue((self.skills / self.name / "SKILL.md").is_file())
        self.assertEqual(bystander.read_text(), "unrelated")

    def test_committed_update_is_preserved_after_interruption(self):
        self.install()
        source = self.changed_checkout()
        self.interrupt_at_commit("update", committed=True, root=source)
        self.cli("recover", "--apply")
        target = self.skills / self.name / "SKILL.md"
        self.assertIn("Record the exact build ID", target.read_text())
        self.assertIn("managed 1.1.2, clean", self.cli("list-skills", root=source))

    def test_recovery_refuses_new_local_files(self):
        self.interrupt_at_commit("install")
        note = self.skills / self.name / "my-notes"
        note.write_text("keep this")
        self.assertIn("outside the recovery snapshots", self.cli("recover", "--apply", expected=1))
        self.assertEqual(note.read_text(), "keep this")

    def test_standalone_diagnostics_execute_from_unrelated_project(self):
        self.cli("install", "--profile", "complete")
        project = self.root / "another project"
        project.mkdir()
        fixtures = ROOT / "tests" / "fixtures" / "diagnostics"
        commands = (
            ("memory-optimization", "memory-report.py", "map", fixtures / "firmware.map"),
            ("cortex-m-fault-analysis", "fault-registers.py", "--core", "cortex-m3", "--cfsr", "0"),
            ("firmware-logging", "firmware-log.py", fixtures / "firmware.log"),
            ("quectel-development", "at-log.py", fixtures / "modem.log"),
            ("gnss-development", "nmea-log.py", fixtures / "observations.nmea"),
            ("yocto-development", "bitbake-log.py", fixtures / "bitbake.log"),
            ("rtos-debugging", "task-stats.py", fixtures / "tasks.csv", "--cores", "2",
             "--elapsed-ticks", "500", "--stack-unit", "words"),
            ("firmware-performance", "trace-stats.py", "latency", fixtures / "latency.csv"),
        )
        for name, script, *args in commands:
            with self.subTest(script=script):
                output = subprocess.check_output([sys.executable, "-B", self.skills / name / "scripts" / script,
                                                  *args, "--json"], cwd=project, env=self.env, text=True, timeout=10)
                self.assertIsInstance(json.loads(output), dict)

    def test_late_user_edits_in_moved_original_survive_uninstall(self):
        for filename in ("extra.txt", "SKILL.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory(dir=self.root) as directory:
                env = {**self.env, "HOME": directory}
                with patch.dict(os.environ, env):
                    installation = Installation()
                    subprocess.run([ROOT / "scripts/install.sh", "--skill", self.name],
                                   env=env, check=True, capture_output=True)
                    target = installation.skills / self.name

                    def save_then_move(source, destination):
                        if source == target:
                            (target / filename).write_text("late editor content")
                        return rename_exclusive(source, destination)

                    with installation.locked(False), patch("deploy.rename_exclusive", save_then_move):
                        data = installation.load()
                        with self.assertRaisesRegex(ValueError, "Moved original changed"):
                            installation.change(data, self.name, data["skills"][self.name], None)
                    transaction, = installation.state.glob("transaction-*")
                    self.assertEqual((transaction / "previous" / filename).read_text(), "late editor content")
                    with self.assertRaisesRegex(ValueError, "Previous package has changed"):
                        installation.recover(installation.load(allow_interrupted=True), True)
                    self.assertEqual((transaction / "previous" / filename).read_text(), "late editor content")

    def test_clean_uninstall_preserves_later_writes_through_open_handle(self):
        self.install()
        path = self.skills / self.name / "SKILL.md"
        with path.open("a") as editor:
            self.cli("uninstall", "--yes")
            self.assertFalse(path.exists())
            editor.write("\nlate open handle write\n")
        archive, = self.ledger.parent.glob("recovered-*")
        self.assertIn("late open handle write", (archive / "previous" / "SKILL.md").read_text())
        self.assertTrue((archive / "operation.json").exists())
        self.assertFalse(list(self.ledger.parent.glob("transaction-*")))

    def test_install_preserves_empty_directory_created_at_publication(self):
        with patch.dict(os.environ, self.env):
            installation = Installation()
            release, inventory = load_release()
            target = installation.skills / self.name
            def create_then_publish(source, destination):
                if destination == target:
                    target.mkdir()
                rename_exclusive(source, destination)
            with installation.locked(False), patch("deploy.rename_exclusive", create_then_publish):
                data = installation.load()
                with self.assertRaises(FileExistsError):
                    installation.change(data, self.name, None,
                                        {"version": release["version"], "files": inventory[self.name]})
            self.assertTrue(target.is_dir())
            self.assertEqual(list(target.iterdir()), [])
            self.assertFalse(list(installation.state.glob("transaction-*")))

    def test_failed_manifest_commit_rolls_back_removal(self):
        self.install()
        args = type("Args", (), {"command": "uninstall", "dry_run": False, "skill": [self.name]})
        release, source = load_release(LIBRARY_ROOT)
        with patch.dict(os.environ, self.env):
            installation = Installation()
            data = installation.load()
            with installation.locked(False), patch("deploy.atomic_json", wraps=atomic_json) as writer:
                def fail_commit(path, payload):
                    if path == self.ledger:
                        raise OSError("simulated commit failure")
                    return atomic_json(path, payload)

                writer.side_effect = fail_commit
                with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                    self.assertFalse(operate(installation, data, release, source, args))
        self.assertTrue((self.skills / self.name / "SKILL.md").is_file())
        self.assertIn(self.name, json.loads(self.ledger.read_text())["skills"])
        self.assertEqual(list(self.ledger.parent.glob("transaction-*")), [])


if __name__ == "__main__":
    unittest.main()

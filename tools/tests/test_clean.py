"""Tests of tools/clean.py and of the disk checks of doctor.py, on real git repositories."""
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clean  # noqa: E402
import doctor  # noqa: E402

IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


class Worktrees(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.main = Path(self.tmp.name).resolve() / "project"
        self.main.mkdir()
        self.git(self.main, "init", "-q", "-b", "main")
        (self.main / ".gitignore").write_text(".claude/worktrees/\nnode_modules/\n.env\n*.db\n")
        self.commit(self.main, "a", "one")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, cwd, *args):
        return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True,
                              env={**os.environ, **IDENTITY}).stdout.strip()

    def commit(self, cwd, name, content):
        (cwd / name).write_text(content)
        self.git(cwd, "add", "-A")
        self.git(cwd, "commit", "-q", "-m", f"change {name}")
        return self.git(cwd, "rev-parse", "HEAD")

    def worktree(self, name="agent-a"):
        path = self.main / ".claude/worktrees" / name
        self.git(self.main, "worktree", "add", "-q", "-b", f"worktree-{name}", str(path))
        return path

    def clean(self, *only, idle=0, apply=True):
        out = io.StringIO()
        with redirect_stdout(out):
            self.status = clean.clean_worktrees(self.main, list(only), idle, apply)
        return out.getvalue()

    def branches(self):
        return self.git(self.main, "branch", "--format", "%(refname:short)").splitlines()

    def assertKept(self, path, reason, **options):
        self.assertIn(reason, self.clean(**options))
        self.assertTrue(path.is_dir())

    def test_a_cherry_picked_worktree_is_removed_with_its_branch(self):
        path = self.worktree()
        done = self.commit(path, "b", "two")
        self.commit(self.main, "c", "the work branch moved on")
        self.git(self.main, "cherry-pick", done)
        (path / "node_modules").mkdir()
        (path / "node_modules/dep.js").write_text("x")
        self.assertIn(f"finished agent-a (worktree-agent-a {done[:9]})", self.clean(apply=False))
        self.assertTrue(path.is_dir())
        self.assertIn("removed", self.clean())
        self.assertFalse(path.exists())
        self.assertEqual(self.branches(), ["main"])

    def test_unintegrated_commits_are_kept(self):
        path = self.worktree()
        self.commit(path, "b", "two")
        self.assertKept(path, "commits not integrated")

    def test_an_unintegrated_merge_is_kept(self):
        path = self.worktree()
        self.git(path, "checkout", "-q", "-b", "side")
        side = self.commit(path, "s", "side")
        self.git(path, "checkout", "-q", "worktree-agent-a")
        own = self.commit(path, "b", "two")
        self.git(path, "merge", "-q", "--no-ff", "-m", "merge", "side")
        self.git(self.main, "cherry-pick", own, side)
        self.assertKept(path, "commits not integrated")

    def test_uncommitted_and_untracked_files_are_kept(self):
        path = self.worktree()
        (path / "new.py").write_text("work")
        self.assertKept(path, "1 uncommitted change(s)")
        (path / "new.py").unlink()
        (path / "a").write_text("edited")
        self.assertKept(path, "1 uncommitted change(s)")

    def test_a_linked_node_modules_does_not_block_and_its_target_survives(self):
        (self.main / "node_modules").mkdir()
        (self.main / "node_modules/dep.js").write_text("x")
        path = self.worktree()
        (path / "node_modules").symlink_to(self.main / "node_modules")  # `node_modules/` does not ignore a link
        self.assertIn("removed", self.clean())
        self.assertTrue((self.main / "node_modules/dep.js").is_file())

    def test_ignored_local_data_is_kept_unless_it_is_a_copy(self):
        path = self.worktree()
        (path / ".env").write_text("KEY=1")
        self.assertKept(path, "ignored files to check: .env")
        (self.main / ".env").write_text("KEY=1")
        (path / "data").mkdir()
        (path / "data/local.db").write_text("rows")
        self.assertKept(path, "ignored files to check: data/local.db")
        (path / "data/local.db").unlink()
        self.assertIn("removed", self.clean())

    def test_a_locked_worktree_is_kept(self):
        path = self.worktree()
        self.git(self.main, "worktree", "lock", "--reason", "agent running", str(path))
        self.assertKept(path, "locked agent running")

    @unittest.skipUnless(Path("/proc/self/cwd").exists(), "needs /proc")
    def test_a_worktree_with_a_process_inside_is_kept(self):
        path = self.worktree()
        process = subprocess.Popen(["sleep", "30"], cwd=path)
        try:
            self.assertKept(path, "a process is working in it")
        finally:
            process.kill()
            process.wait()

    def test_a_recent_worktree_is_kept_unless_it_is_named(self):
        first, second = self.worktree(), self.worktree("agent-b")
        self.assertKept(first, "active 0 min ago", idle=120)
        self.assertIn("removed  agent-a", self.clean(first, idle=120))
        self.assertTrue(second.is_dir())

    def test_an_old_worktree_passes_the_idle_time(self):
        path = self.worktree()
        admin = self.main / ".git/worktrees/agent-a"
        old = time.time() - 3 * 3600
        for item in (path, admin / "HEAD", admin / "index", admin / "logs/HEAD"):
            os.utime(item, (old, old))
        self.assertIn("removed", self.clean(idle=120))

    def test_only_agent_worktrees_are_touched(self):
        other = self.main.parent / "my-own-worktree"
        self.git(self.main, "worktree", "add", "-q", "-b", "mine", str(other))
        self.assertIn("none in .claude/worktrees", self.clean())
        self.assertIn("not an agent worktree", self.clean(other))
        self.assertEqual(self.status, 1)
        self.assertTrue(other.is_dir())

    def test_a_named_branch_survives_its_worktree(self):
        path = self.main / ".claude/worktrees/agent-a"
        self.git(self.main, "worktree", "add", "-q", "-b", "feat/x", str(path))
        self.assertIn("removed", self.clean())
        self.assertIn("feat/x", self.branches())


class Docker(unittest.TestCase):
    IMAGES = [{"Repository": "me/app", "Tag": tag, "ID": image, "CreatedAt": f"2026-12-{day} 10:00:00 +0100 CET"}
              for tag, image, day in (("1", "i1", "01"), ("2", "i2", "02"), ("3", "i3", "03"), ("4", "i4", "04"),
                                      ("latest", "i4", "04"), ("<none>", "i0", "01"))]

    def docker(self, apply):
        calls = []

        def run(*command):
            calls.append(command)
            listed = "\n".join(map(clean.json.dumps, self.IMAGES)) if command[1:3] == ("image", "ls") else "ok"
            return subprocess.CompletedProcess(command, 0, listed, "")

        out = io.StringIO()
        with mock.patch.object(clean, "run", run), redirect_stdout(out):
            self.assertEqual(clean.clean_docker(["me/app"], 2, apply), 0)
        return [c for c in calls if {"rm", "prune"} & set(c)], out.getvalue()

    def test_the_newest_images_and_latest_stay(self):
        self.assertEqual(clean.old_tags(self.IMAGES, 2), ["me/app:1", "me/app:2"])
        self.assertEqual(clean.old_tags([{**self.IMAGES[0], "Tag": "latest"}, *self.IMAGES[1:4]], 3), [])

    def test_nothing_is_deleted_without_apply(self):
        deleting, text = self.docker(apply=False)
        self.assertEqual(deleting, [])
        self.assertIn("would run docker image rm me/app:1 me/app:2", text)

    def test_apply_never_touches_volumes_or_containers(self):
        deleting, _ = self.docker(apply=True)
        self.assertEqual([c[1:3] for c in deleting], [("image", "rm"), ("image", "prune"), ("builder", "prune")])
        self.assertFalse(any({"volume", "container", "system", "--volumes", "--all", "-a"} & set(c) for c in deleting))


class DoctorDisk(unittest.TestCase):
    def test_disk_levels(self):
        for free, level in ((2, doctor.FAIL), (10, doctor.WARN), (50, doctor.OK)):
            with mock.patch.object(doctor.shutil, "disk_usage", return_value=mock.Mock(free=free * 1024 ** 3)):
                found, text = doctor.disk_space(Path("."))
            self.assertEqual(found, level)
            self.assertIn(f"{free} GB free", text)

    def test_untagged_images_warn_when_they_pile_up_and_docker_is_optional(self):
        many = subprocess.CompletedProcess([], 0, "\n".join(f"i{n}" for n in range(11)), "")
        with mock.patch.object(doctor.subprocess, "run", return_value=many):
            self.assertEqual(doctor.untagged_images()[0], doctor.WARN)
        with mock.patch.object(doctor.subprocess, "run", side_effect=FileNotFoundError):
            self.assertIsNone(doctor.untagged_images())


if __name__ == "__main__":
    unittest.main()

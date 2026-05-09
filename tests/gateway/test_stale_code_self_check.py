"""Tests for the gateway stale-code self-check.

The live implementation compares the git HEAD SHA at gateway boot with the
current git HEAD on disk. It must detect real updates without treating ordinary
agent file edits as an update, and it must never self-restart without the
higher-level typed-approval path.
"""

import subprocess
import time
from pathlib import Path

from gateway.run import GatewayRunner, _read_git_head_sha


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=True,
        timeout=20,
        check=True,
    )
    return result.stdout.strip()


def _make_real_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Hermes Test")
    (repo / "gateway").mkdir()
    (repo / "gateway" / "run.py").write_text("# boot\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")
    return repo


def _make_runner(repo_root: Path, *, boot_sha: str | None, boot_wall: float | None = None):
    runner = object.__new__(GatewayRunner)
    runner._repo_root_for_staleness = repo_root
    runner._boot_wall_time = time.time() if boot_wall is None else boot_wall
    runner._boot_git_sha = boot_sha
    runner._cached_current_sha = boot_sha
    runner._cached_current_sha_at = runner._boot_wall_time
    runner._stale_code_restart_triggered = False
    return runner


def test_read_git_head_sha_real_repo(tmp_path):
    repo = _make_real_repo(tmp_path)
    assert _read_git_head_sha(repo) == _git(repo, "rev-parse", "HEAD")


def test_read_git_head_sha_no_git_returns_none(tmp_path):
    assert _read_git_head_sha(tmp_path) is None


def test_detect_stale_code_false_when_sha_unchanged(tmp_path):
    repo = _make_real_repo(tmp_path)
    sha = _read_git_head_sha(repo)
    runner = _make_runner(repo, boot_sha=sha)
    runner._cached_current_sha_at = 0.0
    assert runner._detect_stale_code() is False


def test_detect_stale_code_true_after_git_head_moves(tmp_path):
    repo = _make_real_repo(tmp_path)
    boot_sha = _read_git_head_sha(repo)
    runner = _make_runner(repo, boot_sha=boot_sha)
    (repo / "gateway" / "run.py").write_text("# updated\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "update")
    runner._cached_current_sha_at = 0.0
    assert runner._detect_stale_code() is True


def test_detect_stale_code_ignores_uncommitted_agent_file_edits(tmp_path):
    repo = _make_real_repo(tmp_path)
    boot_sha = _read_git_head_sha(repo)
    runner = _make_runner(repo, boot_sha=boot_sha)
    (repo / "gateway" / "run.py").write_text("# uncommitted agent edit\n")
    runner._cached_current_sha_at = 0.0
    assert runner._detect_stale_code() is False


def test_detect_stale_code_disabled_without_boot_sha(tmp_path):
    repo = _make_real_repo(tmp_path)
    runner = _make_runner(repo, boot_sha=None)
    runner._cached_current_sha_at = 0.0
    assert runner._detect_stale_code() is False


def test_trigger_stale_code_restart_is_non_destructive(tmp_path):
    repo = _make_real_repo(tmp_path)
    boot_sha = _read_git_head_sha(repo)
    runner = _make_runner(repo, boot_sha=boot_sha)
    runner._trigger_stale_code_restart()
    assert runner._stale_code_restart_triggered is True

"""Narrow workaround for Tiny Tapeout support-tools GitPython SHA-256 incompatibility.

The current support-tools release uses GitPython 3.1.45, whose Repo.commit()
cannot parse 64-character SHA-256 refs. Git itself handles these repositories
correctly. These methods only populate non-functional build metadata, so use
the Git CLI for the three metadata queries instead of GitPython's object model.
"""
from __future__ import annotations

import os
import subprocess


def _git(cwd: str, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", cwd, *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


try:
    # With tt_tool.py invoked as ./tt/tt_tool.py, /workspace/tt is sys.path[0].
    # Thus importing 'project' here patches the exact module tt_tool.py loads.
    import project as _tt_project

    def _get_git_remote(self) -> str:
        try:
            return _git(self.local_dir, "remote", "get-url", "origin")
        except (subprocess.CalledProcessError, FileNotFoundError):
            return "N/A"

    def _get_git_commit_hash(self) -> str:
        return _git(self.local_dir, "rev-parse", "HEAD")

    def _get_tt_tools_version(self) -> str:
        tools_dir = os.path.join(self.local_dir, "tt")
        try:
            branch = _git(tools_dir, "symbolic-ref", "--quiet", "--short", "HEAD")
        except subprocess.CalledProcessError:
            branch = "(detached)"
        short_sha = _git(tools_dir, "rev-parse", "--short=8", "HEAD")
        return f"{branch} {short_sha}"

    _tt_project.Project.get_git_remote = _get_git_remote
    _tt_project.Project.get_git_commit_hash = _get_git_commit_hash
    _tt_project.Project.get_tt_tools_version = _get_tt_tools_version
except Exception:
    # Site initialization also runs for pip and unrelated Python commands,
    # before tt-support-tools has necessarily been installed.
    pass

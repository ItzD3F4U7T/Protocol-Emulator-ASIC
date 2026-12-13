"""Compatibility shim for Tiny Tapeout's GitPython metadata calls on SHA-256 repos.

The support-tools code uses GitPython 3.1.45, whose ref parser rejects the
64-character object IDs used by this repository. These values are metadata
only; the actual hardening remains the official Tiny Tapeout flow.
"""
from __future__ import annotations

import os
import subprocess
import sys


def _git(cwd: str, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", cwd, *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


_workspace = os.environ.get("GITHUB_WORKSPACE", os.getcwd())
_tt_dir = os.path.join(_workspace, "tt")
if os.path.isdir(_tt_dir) and _tt_dir not in sys.path:
    # sitecustomize can run before Python prepends the script's own directory.
    sys.path.insert(0, _tt_dir)

try:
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
    print("[PinForge] Tiny Tapeout SHA-256 metadata compatibility active", file=sys.stderr)
except Exception as exc:
    # Do not interfere with Python commands that run before tt-support-tools
    # and its dependencies are installed.
    print(
        f"[PinForge] SHA-256 metadata compatibility not active yet: {type(exc).__name__}: {exc}",
        file=sys.stderr,
    )

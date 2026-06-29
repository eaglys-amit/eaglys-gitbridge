"""Background worker that performs the GitLab -> GitHub mirror transfer.

The transfer uses the lossless git mirror pattern:

    git clone --mirror  <gitlab>   <tmp>
    git -C <tmp> push --mirror <github>

which copies every branch, tag and note verbatim. All work runs off the
GUI thread; progress is reported through Qt signals. Tokens are embedded
in remote URLs only for the subprocess and are redacted from every log
line before it leaves this module.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

from PySide6.QtCore import QThread, Signal

from .github_api import GitHubClient, GitHubError
from .util import inject_token_https, make_redactor, normalize_repo_url


@dataclass
class TransferRequest:
    gitlab_url: str
    gitlab_token: str
    github_owner: str
    github_repo: str
    github_token: str
    is_org: bool = False
    private: bool = True
    validate_only: bool = False


# Ordered step definitions, used by the worker (to emit progress) and the UI
# (to render the live checklist). Keep ids stable.
TRANSFER_STEPS: list[tuple[str, str]] = [
    ("verify_source", "Check GitLab repo access"),
    ("verify_github", "Verify GitHub token"),
    ("check_dest", "Check destination repo"),
    ("create", "Create GitHub repository"),
    ("clone", "Clone source (mirror)"),
    ("push", "Push to GitHub (mirror)"),
    ("default_branch", "Set default branch"),
    ("verify_refs", "Verify transferred refs"),
]
VALIDATE_STEPS: list[tuple[str, str]] = TRANSFER_STEPS[:3]


def steps_for(validate_only: bool) -> list[tuple[str, str]]:
    return VALIDATE_STEPS if validate_only else TRANSFER_STEPS


class TransferWorker(QThread):
    log = Signal(str)
    progress = Signal(str)
    # step id, status in {"running","done","skipped","failed"}
    step = Signal(str, str)
    # success, summary-message
    finished_signal = Signal(bool, str)

    def __init__(self, req: TransferRequest, parent=None):
        super().__init__(parent)
        self._req = req
        self._redact = make_redactor(req.gitlab_token, req.github_token)
        self._proc: subprocess.Popen | None = None
        self._cancelled = False
        self._tmpdir: str | None = None
        self._current_step: str | None = None

    # --- step helpers ---------------------------------------------------

    def _begin_step(self, step_id: str, message: str) -> None:
        self._current_step = step_id
        self.step.emit(step_id, "running")
        self._emit_progress(message)

    def _end_step(self, status: str = "done") -> None:
        if self._current_step is not None:
            self.step.emit(self._current_step, status)
            self._current_step = None

    # --- cancellation ---------------------------------------------------

    def cancel(self) -> None:
        self._cancelled = True
        proc = self._proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass

    # --- logging helpers ------------------------------------------------

    def _emit_log(self, text: str) -> None:
        self.log.emit(self._redact(text.rstrip("\n")))

    def _emit_progress(self, text: str) -> None:
        self.progress.emit(text)
        self._emit_log(f"==> {text}")

    # --- main entry -----------------------------------------------------

    def run(self) -> None:
        req = self._req
        try:
            # 1. Verify the source is reachable with the given token.
            #    Uses `git ls-remote`, which only needs the read_repository
            #    scope — no GitLab REST API access required.
            self._begin_step("verify_source", "Checking access to the GitLab repo…")
            src = inject_token_https(req.gitlab_url, req.gitlab_token)
            default_branch = self._probe_source(src)
            self._emit_log(
                f"GitLab repo reachable (default branch: {default_branch})."
            )
            self._end_step()

            self._begin_step("verify_github", "Verifying GitHub token…")
            gh = GitHubClient(req.github_token)
            gh_user = gh.verify_token()
            self._emit_log(f"GitHub OK: authenticated as '{gh_user}'.")
            self._end_step()

            # 2. Ensure the destination does not already hold content.
            self._begin_step("check_dest", "Checking destination repo…")
            existing = gh.get_repo(req.github_owner, req.github_repo)
            if existing and not existing.empty:
                raise GitHubError(
                    f"Destination '{existing.full_name}' already exists and is "
                    f"not empty. Refusing to overwrite. Choose a different name."
                )
            if existing and existing.empty:
                self._emit_log(
                    f"Destination '{existing.full_name}' already exists but is "
                    f"empty — will reuse it."
                )
            self._end_step()

            if req.validate_only:
                msg = (
                    "Validation passed. Source reachable, both tokens valid, "
                    "destination is free."
                )
                self._emit_progress(msg)
                self.finished_signal.emit(True, msg)
                return

            # 3. Create the destination repo if needed.
            self._begin_step(
                "create", f"Creating GitHub repo {req.github_owner}/{req.github_repo}…"
            )
            if not existing:
                created = gh.create_repo(
                    req.github_owner,
                    req.github_repo,
                    private=req.private,
                    is_org=req.is_org,
                    description=f"Mirrored from {normalize_repo_url(req.gitlab_url)}",
                )
                self._emit_log(f"Created {created.html_url}")
                self._end_step()
            else:
                self._emit_log("Reusing existing empty repo.")
                self._end_step("skipped")

            if self._check_cancel():
                return

            # 4. Mirror clone.
            self._begin_step("clone", "Cloning source (mirror)… this can take a while.")
            self._tmpdir = tempfile.mkdtemp(prefix="git-transfer-")
            mirror_dir = os.path.join(self._tmpdir, "repo.git")
            self._run_git(["clone", "--mirror", src, mirror_dir])
            self._end_step()

            if self._check_cancel():
                return

            # 5. Mirror push.
            self._begin_step("push", "Pushing to GitHub (mirror)…")
            dest_url = f"https://github.com/{req.github_owner}/{req.github_repo}.git"
            dest = inject_token_https(
                dest_url, req.github_token, username="x-access-token"
            )
            self._run_git(["-C", mirror_dir, "push", "--mirror", dest])
            self._end_step()

            if self._check_cancel():
                return

            # 6. Match the default branch on GitHub.
            self._begin_step("default_branch", "Setting default branch on GitHub…")
            if default_branch:
                try:
                    gh.set_default_branch(
                        req.github_owner, req.github_repo, default_branch
                    )
                    self._emit_log(f"Default branch set to '{default_branch}'.")
                    self._end_step()
                except GitHubError as exc:
                    self._emit_log(f"Warning: could not set default branch: {exc}")
                    self._end_step("skipped")
            else:
                self._emit_log("Could not detect a default branch; leaving as-is.")
                self._end_step("skipped")

            # 7. Verify ref counts.
            self._begin_step("verify_refs", "Verifying transferred refs…")
            branches, tags = gh.count_refs(req.github_owner, req.github_repo)
            self._end_step()
            summary = (
                f"Done. {branches} branch(es) and {tags} tag(s) now on "
                f"github.com/{req.github_owner}/{req.github_repo}."
            )
            self._emit_progress(summary)
            self.finished_signal.emit(True, summary)

        except (GitHubError, RuntimeError) as exc:
            self._fail(str(exc))
        except Exception as exc:  # pragma: no cover - unexpected
            self._fail(f"Unexpected error: {exc}")
        finally:
            self._cleanup()

    # --- internals ------------------------------------------------------

    def _probe_source(self, tokenized_url: str) -> str:
        """Confirm read access to the source and return its default branch.

        `git ls-remote --symref <url> HEAD` needs only read access (the
        read_repository scope) and prints the symbolic ref that HEAD points
        to, e.g. `ref: refs/heads/main\tHEAD`. Returns the branch name, or
        "" if it can't be parsed.
        """
        code, out = self._git_capture(["ls-remote", "--symref", tokenized_url, "HEAD"])
        if code != 0:
            hint = ""
            low = out.lower()
            if "access denied" in low or "authentication failed" in low or "403" in low:
                hint = (
                    " — the GitLab token appears invalid or lacks the "
                    "'read_repository' scope / project access."
                )
            raise RuntimeError(f"Cannot access the GitLab repo.{hint}")
        for line in out.splitlines():
            line = line.strip()
            if line.startswith("ref:") and line.endswith("HEAD"):
                ref = line[len("ref:"):].strip().split()[0]
                if ref.startswith("refs/heads/"):
                    return ref[len("refs/heads/"):]
        return ""

    def _git_capture(self, args: list[str]) -> tuple[int, str]:
        """Run a git command, capturing combined output; return (code, text)."""
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        cmd = ["git"] + args
        self._emit_log("$ " + " ".join(cmd))  # redactor masks the token URL
        try:
            proc = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                text=True,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "`git` was not found on PATH. Install Git and try again."
            ) from exc
        if proc.stdout:
            self._emit_log(proc.stdout)
        return proc.returncode, proc.stdout or ""

    def _run_git(self, args: list[str]) -> None:
        """Run a git command, streaming output; raise on non-zero exit."""
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"  # never block on an auth prompt
        cmd = ["git"] + args
        self._emit_log("$ " + " ".join(cmd))  # redactor masks the token URL
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                text=True,
                bufsize=1,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "`git` was not found on PATH. Install Git and try again."
            ) from exc

        assert self._proc.stdout is not None
        for line in self._proc.stdout:
            self._emit_log(line)
        code = self._proc.wait()
        self._proc = None
        if self._cancelled:
            raise RuntimeError("Cancelled by user.")
        if code != 0:
            raise RuntimeError(f"git {args[0]} failed with exit code {code}.")

    def _check_cancel(self) -> bool:
        if self._cancelled:
            self._fail("Cancelled by user.")
            return True
        return False

    def _fail(self, message: str) -> None:
        self._end_step("failed")
        self._emit_log(f"ERROR: {message}")
        self.finished_signal.emit(False, message)

    def _cleanup(self) -> None:
        if self._tmpdir and os.path.isdir(self._tmpdir):
            shutil.rmtree(self._tmpdir, ignore_errors=True)
            self._emit_log("Cleaned up temporary mirror directory.")
        self._tmpdir = None

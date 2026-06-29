"""Minimal GitHub REST API client (api.github.com).

Only what the transfer flow needs: verify the token, check/create the
destination repo, and read/set the default branch.
"""
from __future__ import annotations

from dataclasses import dataclass

import requests

API_ROOT = "https://api.github.com"
_TIMEOUT = 30


class GitHubError(RuntimeError):
    """Raised when a GitHub API call fails."""


@dataclass
class GitHubRepoInfo:
    full_name: str
    default_branch: str
    empty: bool
    html_url: str
    clone_url: str


class GitHubClient:
    def __init__(self, token: str):
        if not token:
            raise GitHubError("A GitHub token is required.")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = path if path.startswith("http") else f"{API_ROOT}{path}"
        try:
            resp = self._session.request(method, url, timeout=_TIMEOUT, **kwargs)
        except requests.RequestException as exc:
            raise GitHubError(f"Network error talking to GitHub: {exc}") from exc
        return resp

    @staticmethod
    def _fail(resp: requests.Response, context: str) -> "GitHubError":
        detail = ""
        try:
            body = resp.json()
            detail = body.get("message", "")
            errors = body.get("errors")
            if errors:
                detail += " — " + "; ".join(
                    e.get("message") or f"{e.get('field')}: {e.get('code')}"
                    for e in errors
                )
        except ValueError:
            detail = resp.text[:300]
        return GitHubError(f"{context} (HTTP {resp.status_code}): {detail}")

    # --- public API -----------------------------------------------------

    def verify_token(self) -> str:
        """Return the authenticated login, or raise GitHubError."""
        resp = self._request("GET", "/user")
        if resp.status_code != 200:
            raise self._fail(resp, "GitHub token check failed")
        return resp.json().get("login", "<unknown>")

    def get_repo(self, owner: str, name: str) -> GitHubRepoInfo | None:
        """Return repo info, or None if it does not exist (404)."""
        resp = self._request("GET", f"/repos/{owner}/{name}")
        if resp.status_code == 404:
            return None
        if resp.status_code != 200:
            raise self._fail(resp, "Failed to look up GitHub repo")
        data = resp.json()
        return GitHubRepoInfo(
            full_name=data["full_name"],
            default_branch=data.get("default_branch", "main"),
            empty=data.get("size", 0) == 0,
            html_url=data.get("html_url", ""),
            clone_url=data.get("clone_url", ""),
        )

    def create_repo(
        self,
        owner: str,
        name: str,
        *,
        private: bool,
        is_org: bool,
        description: str = "",
    ) -> GitHubRepoInfo:
        """Create an empty repo under a user or organization."""
        payload = {
            "name": name,
            "private": private,
            "description": description,
            "auto_init": False,  # must stay empty so the mirror push is clean
        }
        path = f"/orgs/{owner}/repos" if is_org else "/user/repos"
        resp = self._request("POST", path, json=payload)
        if resp.status_code not in (201,):
            raise self._fail(resp, "Failed to create GitHub repo")
        data = resp.json()
        return GitHubRepoInfo(
            full_name=data["full_name"],
            default_branch=data.get("default_branch", "main"),
            empty=True,
            html_url=data.get("html_url", ""),
            clone_url=data.get("clone_url", ""),
        )

    def set_default_branch(self, owner: str, name: str, branch: str) -> None:
        resp = self._request(
            "PATCH", f"/repos/{owner}/{name}", json={"default_branch": branch}
        )
        if resp.status_code != 200:
            raise self._fail(resp, "Failed to set default branch")

    def count_refs(self, owner: str, name: str) -> tuple[int, int]:
        """Return (branch_count, tag_count) using paginated listing."""
        return (
            self._count_paginated(f"/repos/{owner}/{name}/branches"),
            self._count_paginated(f"/repos/{owner}/{name}/tags"),
        )

    def _count_paginated(self, path: str) -> int:
        count = 0
        url = f"{API_ROOT}{path}?per_page=100"
        while url:
            resp = self._request("GET", url)
            if resp.status_code != 200:
                raise self._fail(resp, f"Failed to list {path}")
            count += len(resp.json())
            url = resp.links.get("next", {}).get("url")
        return count

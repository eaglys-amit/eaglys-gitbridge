"""Small shared helpers: URL parsing and secret redaction."""
from __future__ import annotations

import re
from urllib.parse import urlparse, urlunparse


def normalize_repo_url(url: str) -> str:
    """Strip whitespace and a trailing slash from a repo URL."""
    return url.strip().rstrip("/")


def repo_name_from_url(url: str) -> str:
    """Return the bare repo name (no `.git`) from a clone URL.

    e.g. https://gitlab.com/group/sub/project.git -> "project"
    """
    url = normalize_repo_url(url)
    last = url.split("/")[-1] if url else ""
    if last.endswith(".git"):
        last = last[: -len(".git")]
    return last


def inject_token_https(url: str, token: str, username: str = "oauth2") -> str:
    """Embed a token into an https URL for non-interactive git auth.

    Returns e.g. https://oauth2:<token>@host/path.git
    Only used for the git subprocess; never logged unredacted.
    """
    url = normalize_repo_url(url)
    parsed = urlparse(url)
    netloc = f"{username}:{token}@{parsed.netloc}"
    return urlunparse((parsed.scheme or "https", netloc, parsed.path, "", "", ""))


def make_redactor(*secrets: str):
    """Return a function that masks the given secrets in any string."""
    real = [s for s in secrets if s]

    def redact(text: str) -> str:
        if not text:
            return text
        for s in real:
            text = text.replace(s, "***")
        # Also catch tokens that ended up in a userinfo segment of a URL.
        text = re.sub(r"(://)[^/@\s]+@", r"\1***@", text)
        return text

    return redact

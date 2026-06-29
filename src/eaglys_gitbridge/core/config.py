"""Persisted non-secret settings and secure token storage.

Non-secret form values (URLs, owner, visibility) are saved to a JSON config.
Tokens are entered in the UI and stored securely in the OS keyring (macOS
Keychain, Windows Credential Locker, Secret Service on Linux) — never in the
JSON file.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

_CONFIG_DIR = Path.home() / ".config" / "eaglys-gitbridge"
_CONFIG_FILE = _CONFIG_DIR / "settings.json"
_KEYRING_SERVICE = "eaglys-gitbridge"

# Keyring entry names per provider.
_KEYRING_KEY = {"gitlab": "gitlab-token", "github": "github-token"}

try:
    import keyring  # type: ignore

    _HAVE_KEYRING = True
except Exception:  # pragma: no cover - keyring optional/absent
    keyring = None  # type: ignore
    _HAVE_KEYRING = False


@dataclass
class Settings:
    gitlab_url: str = ""
    github_owner: str = ""
    github_repo: str = ""
    is_org: bool = False
    private: bool = True


def load_settings() -> Settings:
    if not _CONFIG_FILE.exists():
        return Settings()
    try:
        data = json.loads(_CONFIG_FILE.read_text())
    except (OSError, ValueError):
        return Settings()
    allowed = {"gitlab_url", "github_owner", "github_repo", "is_org", "private"}
    return Settings(**{k: v for k, v in data.items() if k in allowed})


def save_settings(settings: Settings) -> None:
    _CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    _CONFIG_FILE.write_text(json.dumps(asdict(settings), indent=2))


# --- secure token storage ----------------------------------------------

def keyring_available() -> bool:
    return _HAVE_KEYRING


def save_token(provider: str, token: str) -> bool:
    """Persist (or clear) a provider token in the OS keyring.

    Returns True if the keyring write succeeded. An empty token deletes the
    stored entry.
    """
    if not _HAVE_KEYRING:
        return False
    key = _KEYRING_KEY[provider]
    try:
        if token:
            keyring.set_password(_KEYRING_SERVICE, key, token)
        else:
            delete_token(provider)
        return True
    except Exception:
        return False


def delete_token(provider: str) -> None:
    if not _HAVE_KEYRING:
        return
    try:
        keyring.delete_password(_KEYRING_SERVICE, _KEYRING_KEY[provider])
    except Exception:
        pass


def stored_token(provider: str) -> str:
    """Return the keyring-saved token for a provider, or ""."""
    if not _HAVE_KEYRING:
        return ""
    try:
        return keyring.get_password(_KEYRING_SERVICE, _KEYRING_KEY[provider]) or ""
    except Exception:
        return ""

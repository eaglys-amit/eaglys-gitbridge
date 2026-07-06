# Eaglys GitBridge

A small PySide6 desktop tool that safely transfers a Git repository from
**GitLab to GitHub**, preserving the **full commit history, every branch, and
all tags**.

It uses the lossless Git mirror pattern under the hood:

```sh
git clone --mirror  <gitlab-url>  <tmp>
git -C <tmp> push --mirror  <github-url>
```

`--mirror` copies every ref exactly as-is, so nothing is lost. The destination
GitHub repo is created empty first, so the push can never clobber existing data.

> **Just want to use the app?** See **[USAGE.md](USAGE.md)** for the end-user
> guide: installing the DMG, creating the GitLab/GitHub tokens, and running a
> transfer. The rest of this README is for developers building from source.

## Requirements

- Python 3.10+
- `git` on your `PATH`
- A **GitLab** access token with `read_repository` scope
- A **GitHub** access token with the `repo` scope (and `admin:org` if you create
  the destination under an organization)

## Install & run

This project uses [uv](https://docs.astral.sh/uv/) as its package manager.

```sh
# create the venv and install everything (incl. the project):
uv sync

# run the app:
uv run python main.py
# …or via the installed console script:
uv run eaglys-gitbridge
```

If you prefer plain pip instead:

```sh
pip install -e .
python main.py
```

## Tokens

Tokens are entered directly in the app's **Access Token Status** panel — no
environment variables or `.env` file needed. Click **Save to Keychain** to
store them securely in the OS keyring (macOS Keychain, Windows Credential
Locker, or Secret Service on Linux); they're reloaded automatically next launch.

## Usage

1. Enter the **GitLab repo URL** (e.g. `https://gitlab.com/group/project.git`).
2. Enter the **GitHub owner** (a user or org), pick **User**/**Org**, set the
   **repo name** (auto-filled from the source) and **visibility**.
3. Paste your **GitLab** and **GitHub** access tokens into the token panel.
   Optionally click **Save to Keychain** so you don't re-enter them next time.
4. Click **Validate** to dry-run: it verifies both tokens, that the source is
   reachable, and that the destination name is free — without pushing anything.
5. Click **Transfer** to create the GitHub repo and mirror-push everything.
   Live `git` output streams to the log; **Cancel** aborts and cleans up.
6. On success the tool sets the GitHub default branch to match GitLab and
   reports the branch/tag counts it verified via the API.

Tokens are only ever embedded in remote URLs for the `git` subprocess and are
**redacted from every log line**. Non-secret settings (URLs, owner, visibility)
are saved to `~/.config/eaglys-gitbridge/settings.json`; tokens live only in
the OS keyring.

## Caveats

- **Git LFS** objects are *not* moved by a plain mirror push. If the repo uses
  LFS, after the transfer run:
  ```sh
  git -C <tmp>/repo.git lfs fetch --all <gitlab-url>
  git -C <tmp>/repo.git lfs push --all <github-url>
  ```
- GitHub rejects any push containing a file larger than **100 MB**; the tool
  surfaces the `git` error verbatim if this happens.
- Only repository data (history/branches/tags) is transferred — **not** issues,
  merge requests, wiki, or CI settings.
- Self-hosted GitLab instances are supported (the API base is derived from the
  repo URL host). GitHub is assumed to be `github.com`.

## Building a macOS app

The app is packaged with PyInstaller into a standalone `.app`, then into a DMG.

```sh
# Build dist/Eaglys GitBridge.app
./build_app.sh

# Build EaglysGitBridge.dmg (requires: brew install create-dmg)
./build_dmg.sh
```

`build_app.sh` runs `uv sync --group build` (adding PyInstaller from the `build`
dependency group) and then `pyinstaller eaglys-gitbridge.spec`. To customise the
build, edit [`eaglys-gitbridge.spec`](eaglys-gitbridge.spec) — e.g. set
`target_arch="universal2"` for a fat binary.

The app icon is `eaglys_gitbridge.icns`, generated from
`eaglys-gitbridge-logo.png` (the emblem cropped and framed on the dark
background). To regenerate after changing the logo, recreate the `.iconset` from
a 1024² master and run `iconutil -c icns icon.iconset -o eaglys_gitbridge.icns`.
The spec picks up `eaglys_gitbridge.icns` automatically if present.

Notes for the packaged app:
- **`git` is not bundled** — the app shells out to the system `git`, so the
  target machine needs Git installed (the Xcode Command Line Tools provide it).
- The build is **ad-hoc signed, not notarized**. On first launch macOS Gatekeeper
  may block it; right-click the app → **Open**, or run
  `xattr -dr com.apple.quarantine "Eaglys GitBridge.app"`. For wider distribution,
  add your `codesign_identity` in the spec and notarize.

# Eaglys GitBridge — Usage Guide
This guide walks you through installing the app, creating the two access tokens
it needs, saving them, and running your first transfer. No coding required.

> **What it does:** Eaglys GitBridge copies a Git repository from **GitLab → GitHub**,
> preserving the **full commit history, every branch, and all tags**. It uses a
> lossless mirror (`git clone --mirror` then `git push --mirror`) and creates the
> destination GitHub repo empty first, so it can never overwrite existing data.

---

## 1. Before you start

You need:

- **macOS.**
- **Git installed.** Open **Terminal** and run:
  ```sh
  git --version
  ```
  If it prints a version, you're set. If macOS offers to install the
  *Command Line Tools*, accept — or run `xcode-select --install`. The app uses
  your system `git`; it is **not** bundled.
- **Access to the source GitLab project** you want to copy.
- **A GitHub account** (and, if the destination should live under an
  organization, membership in that org).

---

## 2. Install the app

1. Double-click **`EaglysGitBridge.dmg`**.
2. In the window that opens, **drag the *Eaglys GitBridge* icon onto the
   *Applications* folder**.
3. Open **Applications** and launch **Eaglys GitBridge**.

### First launch: "unidentified developer"

The app is signed ad-hoc but **not notarized**, so macOS Gatekeeper may block the
first launch. Get past it once and macOS remembers your choice:

![Blocking Install](./screenshots/image_mac_1.png)

- Click **完了** option.
- Then go to **Privacy & Security** →　Scroll to GitBridge Section →  **このまま開く** → Click.

![Give Permission](./screenshots/image_mac_2.png)

- Again **このまま開く** → Click

![Allow Access](./screenshots/image_mac_3.png)

---

## 3. Create your access tokens

The app needs two **Personal Access Tokens (PATs)** — one for the GitLab source
(read-only) and one for the GitHub destination (write). Create both before
opening the app, and keep them handy — each is **shown only once**.

### 3a. GitLab token (read access to the source)

1. Sign in to GitLab.
2. Click your **avatar** (top-right) → **Edit profile**.
3. In the left sidebar, click **Access Tokens**.
   *(Alternatively, scope it to one project: open the project → **Settings →
   Access Tokens**.)*

![Create Gitlab PAT](./screenshots/image_gl_1.png)

4. Set a **Token name** (e.g. `gitbridge`) and an **expiration date**.
5. Under **Select scopes**, tick **`read_repository`**.

![Set Gitlab PAT Permission](./screenshots/image_gl_2.png)

1. Click **Create personal access token**.
2. **Copy the token now** and paste it somewhere safe — you won't see it again.

> Only `read_repository` is required; the app reads the repo over Git, it does
> not call the GitLab API.

### 3b. GitHub token (create + push to the destination)

1. Sign in to GitHub.
2. Top-right **profile photo** → **Settings**.
3. Bottom of the left sidebar → **Developer settings**.
4. **Personal access tokens** → **Tokens (classic)**.
5. **Generate new token** → **Generate new token (classic)**. Re-enter your
   password if prompted.
6. Add a **Note** (e.g. `gitbridge`) and an **Expiration**.
7. Tick the scopes:
   - **`repo`** — required (creates the repo and pushes to it).
   - **`admin:org`** — **only** if you will create the destination repo **under
     an organization** (not needed for a repo under your own user account).
8. Click **Generate token**.
9. **Copy the token now** — it's shown only once.

![Create Github PAT](./screenshots/image_gh_1.png)

> Use a **classic** token (the scopes above are classic scopes). Fine-grained
> tokens are not covered by this guide.

🔒 **Keep these secret.** The app embeds them only in the Git command it runs and
**redacts them from every line of the log**. They're never written to disk in
plain text.

---

## 4. Set up your tokens in the app

In the main window, find the **Access Token Status** card (top-right).

- If no tokens are saved yet, it opens in **edit mode** with two password fields
  — **GitLab** and **GitHub**.
- Paste each token into its field. The label next to each flips to a green
  **✓ Set** as soon as a value is present.
- Click **Save to Keychain** to store both securely in the macOS Keychain. The
  card then switches to a compact view showing **✓ Available** for each, and the
  status line reads *"Tokens saved to the OS keychain."*

Saved tokens are **reloaded automatically every time you launch the app**, so you
only do this once. To change them later, click **Update** on the card to return
to edit mode.

> No keychain on this machine? The **Save to Keychain** button is disabled, but
> you can still paste the tokens for a one-off run — they just won't persist.

---

## 5. Transfer a repository

Fill in the form on the left, then use the buttons in the middle.

1. **Source — GitLab**
   - **Gitlab Access Token** Enter copied gitlab access token 
   - **GitHub Access Token** Enter copied github access token 
   - **Save to keychain** save the token into secure keychain
  
  ![](./screenshots/image_app_2.png)

2. **Source — GitLab**
   - **Repo URL** — paste the project's clone URL, e.g.
     `https://gitlab.com/group/project.git`. Self-hosted GitLab works too.
  
  ![Copy Gitlab repo url](./screenshots/image_app_1.png)

3. **Destination — GitHub**
   - **Owner** — the GitHub user or organization name that will own the new repo.
   - **User / Org** — pick which kind of owner that is. *(Org destinations need
     the `admin:org` scope on your GitHub token — see step 3b.)*
   - **Repo name** — auto-filled from the source URL; edit if you want a
     different name.
   - **Visibility** — **Private** (default) or **Public**.
  
  ![Copy Gitlab repo url](./screenshots/image_app_3.png)

4. **Validate** *(dry run — recommended first)*
   Click **Validate**. It runs the first three checks **without pushing
   anything**:
   - *Check GitLab repo access*
   - *Verify GitHub token*
   - *Check destination repo* (confirms the name is free)

   The **Progress** checklist shows each step (○ pending → spinner → ✓ done /
   ✗ failed), and the **Log** panel streams live output.

5. **Transfer**
   Click **Transfer** to run the full mirror. After the three checks above it:
   - *Create GitHub repository*
   - *Clone source (mirror)*
   - *Push to GitHub (mirror)*
   - *Set default branch* (matches GitLab's default branch on GitHub)
   - *Verify transferred refs* (reports the branch/tag counts it confirmed)
  
  ![Copy Gitlab repo url](./screenshots/image_app_4.png)

   **Cancel** stops a run in progress and cleans up.

6. **Done.** When all steps show ✓, your repository — full history, all branches,
   all tags — is on GitHub with the default branch matching the source.

---

## 6. Troubleshooting

| Symptom | Fix |
| --- | --- |
| **"Cannot access the GitLab repo"** — token appears invalid or lacks `read_repository` | Recheck the GitLab token and that it has the **`read_repository`** scope and access to that project. |
| GitHub token rejected at *Verify GitHub token* | Token is wrong/expired, or missing the **`repo`** scope. Generate a new classic token (step 3b). |
| Creating an **org** repo fails | Your GitHub token needs the **`admin:org`** scope. Add it and re-create the token. |
| **"Destination already exists"** | The repo name is taken under that owner. Pick a different **Repo name** (Validate catches this before any push). |
| Push fails on a large file | GitHub rejects any file **larger than 100 MB**. The exact `git` error is shown in the log; you'll need to remove/relocate the file before transferring. |
| **`git` not found** | Install the Xcode Command Line Tools: `xcode-select --install`. |
| App won't open ("unidentified developer") | Right-click → **Open**, or run the `xattr` command in step 2. |

---

## 7. What is — and isn't — transferred

**Transferred:** complete commit history, every branch, and all tags.

**Not transferred:** issues, merge/pull requests, the wiki, and CI/CD settings —
only the repository's Git data moves.

**Git LFS:** a plain mirror push does **not** move LFS objects. If your repo uses
LFS, after a successful transfer run (paths from the log):

```sh
git -C <tmp>/repo.git lfs fetch --all <gitlab-url>
git -C <tmp>/repo.git lfs push  --all <github-url>
```

---

## 8. Where your data lives

- **Tokens:** only in the **macOS Keychain** — never in a plain-text file.
- **Other settings** (URLs, owner, repo name, visibility):
  `~/.config/eaglys-gitbridge/settings.json`.
- GitHub is assumed to be **github.com**. The GitLab side may be **gitlab.com or
  any self-hosted instance** (derived from the repo URL).

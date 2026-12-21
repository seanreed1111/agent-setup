---
name: gitleaks-install-instructions
description: Read this when you install or upgrade gitleaks on WSL, add a .gitleaks.toml or a pre-commit hook that scans for secrets, scan a repo by hand, or handle a gitleaks finding. Also read it when a test, fixture or example needs a fake password, token or API key (it must contain FAKEFAKEFAKE). Skip it for any other task.
---

# Gitleaks install and setup on WSL

This guide installs gitleaks on WSL (Ubuntu) from the official release binary, then sets it up to block secrets from being committed. It covers four things: installing a pinned, checksum-verified binary; a `.gitleaks.toml` (bundled as `gitleaks.toml`) that adds Mistral, AI-provider and password rules and lets test fixtures through when their fake secrets contain `FAKEFAKEFAKE`; a git pre-commit hook that scans every commit; and how to scan a repo by hand.

Version used: **gitleaks 8.30.1** (latest release as of 2026-12-19).

## Contents

1. [Install the release binary](#1-install-the-release-binary)
2. [Add the config file](#2-add-the-config-file)
3. [Add the pre-commit hook](#3-add-the-pre-commit-hook)
4. [Scan by hand](#4-scan-by-hand)
5. [Dos and don'ts](#5-dos-and-donts)

## 1. Install the release binary

This step downloads the release, checks it against the published checksums, and puts `gitleaks` on your `PATH`. Run it in your WSL shell. It needs `curl`, `tar` and `sha256sum`, which Ubuntu ships with.

```bash
GITLEAKS_VERSION=8.30.1
cd "$(mktemp -d)"
curl -fsSLO "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz"
curl -fsSLO "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_checksums.txt"
sha256sum --ignore-missing -c "gitleaks_${GITLEAKS_VERSION}_checksums.txt"
```

The last command must print `gitleaks_8.30.1_linux_x64.tar.gz: OK`. If it prints anything else, stop and don't install. As a second check, the SHA-256 of the 8.30.1 x64 archive is:

```text
551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
```

Then unpack it and install it for your user:

```bash
tar -xzf "gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" gitleaks
mkdir -p "$HOME/.local/bin"
install -m 0755 gitleaks "$HOME/.local/bin/gitleaks"
```

Ubuntu's `~/.profile` adds `~/.local/bin` to `PATH` when the folder exists, but only at login. If `command -v gitleaks` prints nothing, add it yourself and reload:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
source "$HOME/.bashrc"
```

Check the install. It should report version 8.30.1:

```bash
gitleaks --version
```

On an ARM machine (`uname -m` prints `aarch64`), use `linux_arm64` in place of `linux_x64` in the file names above, and skip the second check, since that hash is for x64 only.

## 2. Add the config file

This step adds a `.gitleaks.toml` at the root of your repo. The config is bundled with this skill as [`gitleaks.toml`](gitleaks.toml). It does four things:

- keeps every built-in gitleaks rule (Anthropic, OpenAI, GitHub, AWS and hundreds more);
- adds rules for what the built-in ones miss: Mistral keys (gitleaks has no Mistral rule), other AI providers' keys (`sk-` keys such as DeepSeek and OpenRouter, Groq, xAI, Replicate, LangSmith, Tavily, Pinecone, Fireworks), Azure storage keys, and passwords in connection URLs or quoted password assignments;
- lets a finding through when the secret itself contains `FAKEFAKEFAKE`, between the `--- BEGIN FAKE-KEY ALLOWLIST ---` and `--- END FAKE-KEY ALLOWLIST ---` markers;
- lets Claude Code `anthropic-beta` feature names (lowercase words and a date, such as `interleaved-thinking-2025-05-14`) through the `generic-api-key` rule only, since session transcripts are full of them.

The rule for tests is simple: any fake password, secret or API key a test needs must contain `FAKEFAKEFAKE`. Keep the provider's real shape (prefix, length, characters) and fill the rest with random characters, for example:

```python
FAKE_OPENAI_KEY = "sk-proj-Q7vLm2XcR9tB4nWFAKEFAKEFAKEe8YhJ3kPz6sDa1UoGi5fTbN0qVwZr"
FAKE_MISTRAL_KEY = "mstrlK4vQ9xT2bLmFAKEFAKEFAKEp7RzW3nYc8HdJ5"
```

Copy the bundled file to your repo root and commit it:

```bash
cp skills/gitleaks-install-instructions/gitleaks.toml .gitleaks.toml
git add .gitleaks.toml
```

Use the file as it is. Add repo-specific rules only at the end, and never remove the Mistral rules or the allowlist markers. The bundled file is a copy of the owner's base config, and so is this repo's own `.gitleaks.toml`; keep both identical to it.

### The `[extend]` block is required

Every `.gitleaks.toml` must start with this block, right after `title`:

```toml
[extend]
useDefault = true
```

It makes the file **add to** gitleaks' built-in config instead of replacing it, in both directions:

- **Detection rules:** all of gitleaks' built-in rules (OpenAI, Anthropic, GitHub, AWS and hundreds more), plus the file's own rules (Mistral, other AI providers, Azure storage keys, passwords).
- **Exclusions (allowlists):** all of gitleaks' built-in exclusions, plus the file's own (`FAKEFAKEFAKE`).

Without `[extend]`, gitleaks uses **only** what is written in the file. Every built-in rule is gone, and only the Mistral rules are left, so OpenAI, GitHub and AWS keys go through.

A scan of test files with keys in them (gitleaks 8.30.1) shows the difference:

| File | With `[extend]` | Without `[extend]` |
|---|---|---|
| `src/app.py` with a GitHub token | caught (built-in `github-pat` rule) | missed: there's no GitHub rule in the file |
| `src/m.py` with a Mistral key | caught (the file's Mistral rule) | caught (the file's Mistral rule) |
| `node_modules/x/a.js` with a GitHub token | skipped by a built-in exclusion | missed |
| `package-lock.json` with a GitHub token | skipped by a built-in exclusion | missed |
| `vendor/b.py` with a GitHub token | caught: `vendor/` isn't a built-in exclusion | missed |

The file never mentions `node_modules` or lock files, yet they were skipped: the built-in exclusions are inherited. They are gitleaks' choice and can change when you upgrade. To see exactly what is inherited, read `config/gitleaks.toml` in the gitleaks repo at the pinned version.

Check that a config extends the defaults before you trust it:

```bash
python3 -c "import tomllib; print(tomllib.load(open('.gitleaks.toml', 'rb')).get('extend', {}).get('useDefault'))"
# expect: True
```

If it prints anything other than `True`, stop: the config replaces the defaults instead of extending them.

Gitleaks reads `.gitleaks.toml` from the folder it scans, so every command below picks it up when you run it from the repo root.

## 3. Add the pre-commit hook

This step adds a plain git hook (no extra framework) that scans what you've staged before every commit. If it finds a secret, the commit stops.

From the repo root:

```bash
cat > .git/hooks/pre-commit <<'HOOK'
#!/usr/bin/env bash
set -euo pipefail
exec gitleaks git --pre-commit --staged --redact --verbose
HOOK
chmod +x .git/hooks/pre-commit
```

What the flags do: `--pre-commit --staged` scans only the staged changes, `--redact` hides the secret in the output, and `--verbose` shows the file, line and rule for each finding.

Git doesn't copy hooks when a repo is cloned, so run this once in every clone. If `gitleaks` isn't on `PATH`, the hook fails and the commit stops, which is the safe default.

## 4. Scan by hand

These commands scan without committing. Run them from the repo root.

| What to scan | Command |
|---|---|
| Staged changes, same as the hook | `gitleaks git --pre-commit --staged --redact -v` |
| Full git history | `gitleaks git --redact -v` |
| Files on disk, including untracked ones | `gitleaks dir --redact -v .` |
| Full history, saved as a JSON report | `gitleaks git --redact --report-path gitleaks-report.json` |

Each command exits with code 1 when it finds a leak and 0 when it doesn't. Keep any report file out of git, since it lists where secrets were found.

## 5. Dos and don'ts

- ✅ Pin the version and check the checksum every time you install or upgrade.
- ✅ Put `FAKEFAKEFAKE` inside every fake password, secret or API key in tests.
- ✅ Run `gitleaks git --redact -v` once on an existing repo before you trust the hook, since the hook only looks at new commits.
- ✅ Treat a found secret as leaked: rotate it, then remove it.
- ❌ Don't commit with `git commit --no-verify`; it skips the hook.
- ❌ Don't remove or change the `[extend]` block (`useDefault = true`) in any `.gitleaks.toml`; without it every built-in rule is gone.
- ❌ Don't widen the allowlist (paths, other words, `regexTarget = "line"`) to make a finding go away.
- ❌ Don't use `gitleaks:allow` comments to wave through a real-looking value; give it `FAKEFAKEFAKE` instead.
- ❌ Don't use git-secrets for this; gitleaks is the tool for these repos.

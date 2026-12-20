---
name: running-commands-with-the-mistral-api-key
description: Read this when code or a command needs the Mistral API key (embeddings, chat, any Mistral client), when you see "MISTRAL_API_KEY is not set", or when you set up the with-mistral wrapper or settings.py in a project. Built to keep the Mistral API key out of the parent (agent or shell) environment. Every uv command that needs the key must run through ~/.local/bin/with-mistral, e.g. `~/.local/bin/with-mistral uv run my-app ingest`. Never read the key file, create a .env file or export the key to fix a missing key. Skip it for any other task.
---

# Running commands with the Mistral API key

> **Required.** This setup is built to protect the Mistral API key from ever being loaded into the parent environment, meaning your shell or the coding agent's shell. The key exists only inside the one child command that needs it. So every `uv` command that needs the key (`uv run`, `uv run pytest` for tests that call Mistral, any script or entry point that uses a Mistral client) **must** be run through `~/.local/bin/with-mistral`:
>
> ```bash
> ~/.local/bin/with-mistral uv run my-app ingest
> ```
>
> Running the same `uv` command without the wrapper fails on purpose with `MISTRAL_API_KEY is not set`. The fix is always to rerun it with the `~/.local/bin/with-mistral` prefix, never to export the key, read the key file or create a `.env` file.

This guide gives the Mistral API key to one command at a time and keeps it away from the coding agent. It has two parts that work together:

- **`with-mistral`**, a small wrapper script. It reads the key from a private file and starts one command with `MISTRAL_API_KEY` set. Only that command gets the key.
- **[`settings.py`](settings.py)**, a module you copy into your project. It reads `MISTRAL_API_KEY` from the environment and nowhere else, keeps it as a pydantic `SecretStr`, and stops the command at once, with a message that names the fix, when the key is missing.

So a command run through `with-mistral` works, and the same command run without it fails before doing any work. You can't make a weak agent remember the wrapper, but you can make forgetting it fail loudly and point to the fix.

Versions used: **pydantic 2.14.4**, **pydantic-settings 2.16.4** (latest as of 2026-12-19). The examples pass the gate in [AGENT-SETUP-README.md](../../AGENT-SETUP-README.md) with the pinned uv, ruff, ty and pytest.

## Contents

1. [How it works](#1-how-it-works)
2. [Store the key](#2-store-the-key)
3. [Install the wrapper](#3-install-the-wrapper)
4. [Add settings.py to the project](#4-add-settingspy-to-the-project)
5. [Test it](#5-test-it)
6. [Keep the agent on the right path](#6-keep-the-agent-on-the-right-path)
7. [What this cannot do](#7-what-this-cannot-do)
8. [Dos and don'ts](#8-dos-and-donts)

## 1. How it works

Every process has its own environment variables. A child process starts with a copy of its parent's environment, and nothing it sets flows back to the parent. The wrapper uses this:

```text
your shell / the agent's shell      no MISTRAL_API_KEY
  └─ with-mistral uv run my-app ingest
       reads ~/.config/mistral/api_key
       └─ uv run my-app ingest         MISTRAL_API_KEY set here only
            └─ require_mistral_key()    finds it, wraps it in SecretStr
     command exits                     the variable is gone
```

The agent sees the text `with-mistral uv run my-app ingest`. That text doesn't contain the key, and neither does the agent's own environment, so `env` or `printenv` in the agent's shell shows nothing.

`settings.py` only reads the environment. It doesn't know about the wrapper or the key file. That is deliberate: if code could also read the key file or a `.env` file, a run without the wrapper would still work, and the agent would never learn to use it.

## 2. Store the key

Create an API key in the Mistral console (La Plateforme) for this work only, in a workspace with a spending limit. Then run this in a WSL terminal. The key isn't shown on screen and isn't saved in your shell history:

```bash
install -d -m 700 ~/.config/mistral
( umask 077
  read -rsp 'Paste Mistral key, then press Enter: ' k; echo
  printf '%s\n' "$k" > ~/.config/mistral/api_key
  unset k )
```

Check it without printing it:

```bash
stat -c '%a %n' ~/.config/mistral ~/.config/mistral/api_key   # expect 700 and 600
wc -c < ~/.config/mistral/api_key                            # expect more than 25; keys have no fixed length
```

Never put the key in a `.env` file, in `~/.bashrc` or in any file inside a repo.

## 3. Install the wrapper

Create it once:

```bash
cat > ~/.local/bin/with-mistral <<'EOF'
#!/usr/bin/env bash
# Run one command with MISTRAL_API_KEY set from ~/.config/mistral/api_key.
# The key exists only in that command's environment, never in the caller's shell.
set -euo pipefail
key_file="$HOME/.config/mistral/api_key"
if [[ $# -eq 0 ]]; then
  echo "usage: with-mistral COMMAND [ARGS...]" >&2
  exit 2
fi
if [[ ! -s "$key_file" ]]; then
  echo "with-mistral: $key_file is missing or empty" >&2
  exit 1
fi
MISTRAL_API_KEY="$(< "$key_file")" exec "$@"
EOF
chmod 700 ~/.local/bin/with-mistral
```

What each part does:

- `[[ ! -s "$key_file" ]]` stops with exit 1 when the key file is missing or empty, so a bad setup fails here instead of passing an empty key along.
- `$(< "$key_file")` reads the file and drops the trailing newline.
- `exec "$@"` replaces the wrapper with your command, so exit codes and signals pass straight through.

Use it in front of every `uv` command that needs the key. This is required, not optional: the key is never in the parent environment, so the wrapper is the only way a command gets it:

```bash
~/.local/bin/with-mistral uv run my-app ingest
```

If `~/.local/bin` is on your `PATH`, plain `with-mistral uv run ...` runs the same script.

## 4. Add settings.py to the project

1. Add the dependency:

   ```bash
   uv add pydantic-settings
   ```

2. Copy [`settings.py`](settings.py) to `src/my_app/settings.py` and change the example command in `MISSING_KEY_MESSAGE` to your project's real one.

3. Call `require_mistral_key()` **first** in every command that needs the key, before reading files or calling anything else. Pass the key on with `.get_secret_value()` at the point of use:

   ```python
   from langchain_mistralai import MistralAIEmbeddings

   from my_app.settings import require_mistral_key


   def ingest() -> None:
       """Embed every document and save the index."""
       key = require_mistral_key()  # exits here when run without with-mistral
       embeddings = MistralAIEmbeddings(api_key=key)
       ...
   ```

   Commands that don't need Mistral (keyword search, listing files) must not call it, so they keep working without the wrapper.

What `settings.py` does, and why:

| Part | Why |
|---|---|
| `MistralSecrets(BaseSettings)` with `mistral_api_key: SecretStr` | pydantic-settings reads `MISTRAL_API_KEY` from the environment (names match case-insensitively). `SecretStr` prints and logs as `**********`. |
| No `env_file` in `model_config` | A `.env` file is ignored, so it can't stand in for the wrapper. A test proves this. |
| `Field(min_length=1)` and the blank check | An empty or whitespace-only variable counts as missing. |
| `require_mistral_key()` catches `ValidationError` and raises `SystemExit(MISSING_KEY_MESSAGE) from None` | The command exits with code 1 and one clear message instead of a pydantic traceback. `from None` drops the pydantic error, which only says "field required". |
| `MISSING_KEY_MESSAGE` names the fix and the wrong fixes | The error output is the instruction a weak agent actually reads. Telling it not to read the key file or create a `.env` blocks the likeliest wrong fixes. |

## 5. Test it

Tests never use the real key. Use a fake in Mistral's shape that contains `FAKEFAKEFAKE`, so the gitleaks hooks let it through (see `gitleaks-install-instructions`), and set or remove it with `monkeypatch`. Save as `tests/test_settings.py`:

```python
from pathlib import Path

import pytest

from my_app.settings import MISSING_KEY_MESSAGE, require_mistral_key

# Fake key in Mistral's shape; FAKEFAKEFAKE lets it through the gitleaks hooks.
FAKE_KEY = "mstrlK4vQ9xT2bLmFAKEFAKEFAKEp7RzW3nYc8HdJ5"  # mstrl prefix, like a current key


def test_returns_key_when_wrapper_set_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MISTRAL_API_KEY", FAKE_KEY)

    key = require_mistral_key()

    assert key.get_secret_value() == FAKE_KEY
    assert str(key) == "**********"


def test_exits_with_fix_when_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)

    with pytest.raises(SystemExit) as exc_info:
        require_mistral_key()

    assert exc_info.value.code == MISSING_KEY_MESSAGE


@pytest.mark.parametrize("value", ["", "   "], ids=["empty", "spaces"])
def test_exits_with_fix_when_key_blank(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("MISTRAL_API_KEY", value)

    with pytest.raises(SystemExit) as exc_info:
        require_mistral_key()

    assert exc_info.value.code == MISSING_KEY_MESSAGE


def test_ignores_dotenv_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    (tmp_path / ".env").write_text(f"MISTRAL_API_KEY={FAKE_KEY}\n")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit) as exc_info:
        require_mistral_key()

    assert exc_info.value.code == MISSING_KEY_MESSAGE
```

Every command that calls `require_mistral_key()` should also have one test that removes the variable and expects `SystemExit`, so nobody can later move the call below real work without a test failing.

Then check the real thing by hand, once, from a shell without the key:

```bash
[ -z "${MISTRAL_API_KEY-}" ] && echo clean       # expect: clean
uv run my-app ingest; echo "exit=$?"           # expect: the message, exit=1
with-mistral uv run my-app ingest; echo "exit=$?" # expect: it runs, exit=0
[ -z "${MISTRAL_API_KEY-}" ] && echo clean       # expect: clean again
```

## 6. Keep the agent on the right path

- **Name the command where the agent looks first.** Add to the project's `AGENTS.md`: "Commands that need Mistral run as `with-mistral uv run my-app <command>`. If you see `MISTRAL_API_KEY is not set`, rerun the same command with that prefix. Never read the key file, create a `.env` file or export the key."
- **Give it one short command.** Optionally add a `justfile` recipe or a script per command (for example `just ingest` running `with-mistral uv run my-app ingest`), so the agent has nothing to assemble.
- **Keep the secret-location rule.** Hard rule 7 in `AGENTS.md` already forbids reading `~/.config/` and printing environment variables, and [`.claude/settings.json`](.claude/settings.json) denies those reads for Claude Code. Use your agent's equivalent if it has one.
- **Start the agent from a clean shell.** Check `[ -z "${MISTRAL_API_KEY-}" ] && echo clean` first. If the key is exported in your profile, the agent's shell inherits it and the whole setup is moot.

## 7. What this cannot do

- It can't force the agent to use the wrapper. It can only make the bare command fail at once, with the fix in the message.
- It can't stop an agent that ignores the message and reads `~/.config/mistral/api_key` itself. Only a hard deny rule in the agent (like the one in `.claude/settings.json`) or watching its tool calls stops that.
- The child process holds the real key. Code that prints `key.get_secret_value()` or dumps `os.environ` leaks it into the output the agent reads. Only call `get_secret_value()` where the key is handed to the client.

## 8. Dos and don'ts

Do:

- Run every `uv` command that needs the key through `~/.local/bin/with-mistral`, so the key stays out of the parent environment.
- Call `require_mistral_key()` as the first line of every command that needs the key, and test that it exits when the key is missing.
- Keep the key in `~/.config/mistral/api_key`, mode 600, in a directory with mode 700.
- Use fake keys containing `FAKEFAKEFAKE` in tests, set with `monkeypatch.setenv`.

Don't:

- Read the key file from Python, add `env_file` to the settings, or add a fallback path. Each one makes the wrapper optional.
- Export `MISTRAL_API_KEY` in your shell or profile, or put it in a `.env` file.
- Print, log or return the key. Pass the `SecretStr` around and unwrap it only at the client.
- Catch the `SystemExit` from `require_mistral_key()` to carry on without the key.

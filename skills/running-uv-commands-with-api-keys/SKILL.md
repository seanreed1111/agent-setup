---
name: running-uv-commands-with-api-keys
description: Read this before you run any uv command that needs the OpenAI key, the Mistral key or both, and whenever you see "OPENAI_API_KEY is not set" or "MISTRAL_API_KEY is not set". It tells you which prefix to put in front of the command - ~/.local/bin/with-openai, ~/.local/bin/with-mistral, or both. Never read a key file, create a .env file or export a key. Skip it for commands that need no API key.
---

# Running uv commands with API keys

The API keys are **never** in your shell, on purpose. This protects them: you, the agent, can't see, print or leak them. A key exists only inside the one command that needs it, and the wrapper gives it to that command.

So you never set a key yourself. You put a wrapper in front of the command.

## Pick the prefix

| The command needs | Run it as |
|---|---|
| OpenAI only | `~/.local/bin/with-openai uv run my-app ingest` |
| Mistral only | `~/.local/bin/with-mistral uv run my-app ingest` |
| OpenAI **and** Mistral | `~/.local/bin/with-openai ~/.local/bin/with-mistral uv run my-app ingest` |
| No API key | `uv run my-app ingest` (no prefix) |

Rules:

- Write the full path `~/.local/bin/...` every time. It works even when `~/.local/bin` isn't on `PATH`.
- For both keys, put one wrapper after the other, as in the table. Order doesn't matter. Each wrapper adds its key and starts the rest of the line.
- Change nothing else in the command. Only add the prefix.
- This works for any `uv` command: `uv run my-app ...`, `uv run pytest ...`, `uv run python -m my_app ...`.

## How to know which key a command needs

Check these in order and stop at the first one that answers:

1. **The project's `AGENTS.md` or README** names the command and its prefix. Use exactly that.
2. **The code.** A command that calls `require_openai_key()` needs OpenAI. One that calls `require_mistral_key()` needs Mistral. If it calls both, it needs both.
3. **Just run it.** If you still don't know, run it without a prefix. A missing key stops it at once, before any work, and the error names the key. Then use the table below.

## When a command fails

| You see | Do this |
|---|---|
| `OPENAI_API_KEY is not set` | Rerun the **same** command with `~/.local/bin/with-openai` added at the front. Keep any prefix it already had. |
| `MISTRAL_API_KEY is not set` | Rerun the **same** command with `~/.local/bin/with-mistral` added at the front. Keep any prefix it already had. |
| One key error, then after the fix the other | The command needs both. Use the double prefix from the table. |
| `with-openai: ... is missing or empty` or `with-mistral: ... is missing or empty` | **Stop.** The key file isn't set up. Tell the human which one. Don't try to fix it. |
| `with-openai: No such file or directory` (or the same for `with-mistral`) | **Stop.** The wrapper isn't installed. Tell the human. |
| `401`, `Unauthorized` or `invalid api key` from the API | **Stop.** The key is wrong or revoked. Tell the human. |

Example: you ran `~/.local/bin/with-openai uv run my-app ingest` and got `MISTRAL_API_KEY is not set`. Rerun it as:

```bash
~/.local/bin/with-mistral ~/.local/bin/with-openai uv run my-app ingest
```

## Never do these

Each of these is wrong even if it seems to make the command work:

- Read, `cat`, open or copy anything under `~/.config/openai/` or `~/.config/mistral/`.
- `export OPENAI_API_KEY=...` or `export MISTRAL_API_KEY=...`, or set either one in front of a command yourself.
- Create or edit a `.env` file, or add a key to any file.
- Run `env`, `printenv` or `echo $OPENAI_API_KEY` to "check" a key. It's not in your shell, and inside a wrapped command printing it leaks it.
- Run a whole shell through a wrapper (`with-openai bash`) to get the key into an interactive session.
- Change code to read a key from a file, or catch the `SystemExit` the missing-key check raises.

## Setting up a project (for the human)

This skill is only about running commands. Setting things up is in the two single-key skills:

- `running-commands-with-the-openai-api-key`: storing the key, the `with-openai` script, `settings.py` and its tests.
- `running-commands-with-the-mistral-api-key`: the same for Mistral.

If a project needs both keys, copy both `settings.py` files under different names, for example `src/my_app/openai_settings.py` and `src/my_app/mistral_settings.py`. Then list each command with its full prefix in the project's `AGENTS.md`, so an agent never has to guess.

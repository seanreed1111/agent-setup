# How Lunar Works

[Lunar](https://github.com/gszr/lunar) is an AI-powered development harness designed to supercharge your coding workflow. Here's a comprehensive breakdown of how it operates:

## Table of contents

- [Quickstart: Lunar commands](#quickstart-lunar-commands)
  - [Launch options (shell)](#launch-options-shell)
  - [Slash commands (inside Lunar)](#slash-commands-inside-lunar)
  - [Keys](#keys)
- [Core Architecture](#core-architecture)
  - [1. AI Model Integration](#1-ai-model-integration)
  - [2. Tool System](#2-tool-system)
  - [3. Project Management](#3-project-management)
- [Workflow Process](#workflow-process)
  - [Step 1: Request Processing](#step-1-request-processing)
  - [Step 2: Intent Understanding](#step-2-intent-understanding)
  - [Step 3: Tool Execution](#step-3-tool-execution)
  - [Step 4: Response Generation](#step-4-response-generation)
  - [Step 5: Data Logging](#step-5-data-logging)
- [Example Workflow](#example-workflow)
- [Key Features](#key-features)
  - [Context Awareness](#context-awareness)
  - [Safety Mechanisms](#safety-mechanisms)
  - [Performance Optimization](#performance-optimization)
- [Configuration](#configuration)
  - [Current `~/.lunar/control/init.lua`](#current-lunarcontrolinitlua)
  - [Stack references: the `stack` table](#stack-references-the-stack-table)
- [Development Environment Integration](#development-environment-integration)
  - [File System Access](#file-system-access)
  - [Command Execution](#command-execution)
  - [Language Support](#language-support)
- [Data Flow](#data-flow)
- [Best Practices](#best-practices)
- [Limitations](#limitations)
- [Advanced Usage](#advanced-usage)
  - [Chaining Commands](#chaining-commands)
  - [Project Management](#project-management)
  - [Debugging](#debugging)
- [Troubleshooting](#troubleshooting)
- [Adding an OpenAI API key for embeddings](#adding-an-openai-api-key-for-embeddings)
  - [Why not a `.env` file in the repo?](#why-not-a-env-file-in-the-repo)
  - [1. Create the key](#1-create-the-key)
  - [2. Store it in a private file](#2-store-it-in-a-private-file)
  - [3. Use it, one command at a time](#3-use-it-one-command-at-a-time)
  - [4. Reading it in Python](#4-reading-it-in-python)
  - [5. Make Lunar use `with-openai`](#5-make-lunar-use-with-openai)
  - [6. Keep Lunar away from it](#6-keep-lunar-away-from-it)
  - [7. Commit protection](#7-commit-protection)
  - [8. If the key leaks](#8-if-the-key-leaks)
- [Summary](#summary)

## Quickstart: Lunar commands

Start Lunar from your project folder, then type commands at the prompt. Typing `/` opens
completion: Tab or Up/Down cycles, Enter accepts. Source: Lunar's `src/commands/completion.rs` and
`docs/`, read on 2026-12-19.

### Launch options (shell)

| Command | What it does |
|---|---|
| `lunar` | Open the TUI |
| `lunar -c` | Continue the latest mission for the current directory |
| `lunar -m` | Open the mission log |
| `lunar -m <file-or-label>` | Resume one mission by filename or label (a date filters the list) |
| `lunar --debug` | Log model HTTP requests and responses to `$LUNAR_HOME/recorder/debug.log` (sensitive) |
| `lunar --help` | Show launch options |

`-c` and `-m` can't be combined.

### Slash commands (inside Lunar)

| Command | What it does |
|---|---|
| `/help` | List commands and key bindings |
| `/model` | Pick a model, or `/model <id>` to set one directly |
| `/models refresh` | Refresh discovered model catalogs |
| `/thinking` | Pick the model's reasoning effort, or `/thinking <level>` |
| `/format <name>` | Set the API format: `response`, `chat_completions` or `messages` (until exit) |
| `/config` | Edit and reload `init.lua` |
| `/context` | Summarize what the model sees; `/context raw` shows the exact text |
| `/compact [focus]` | Summarize older context (never automatic); optional focus instructions |
| `/new` | Start a new mission |
| `/name` | Name the current mission |
| `/mission` | Show the mission file path |
| `/resume` | Pick an earlier mission in this directory |
| `/btw <question>` | Ask a tool-free aside during a turn; it stays out of later context |
| `/markdown` or `/md` | Toggle Markdown formatting in replies |
| `/debug` | Toggle provider response-header cards |
| `/request` | Show the next prompt as a curl command. `full` adds context, `slim` omits tools, `copy` copies the latest (includes credentials) |
| `/login`, `/logout` | Sign in to, or remove a saved credential for, a provider (xAI, OpenAI, Anthropic) |
| `/quit` or `/q` | Quit |

### Keys

| Key | Action |
|---|---|
| Enter | Send |
| Shift+Enter or Ctrl+J | New line |
| Esc | Abort a turn, or clear the editor |
| Ctrl+D | Quit |
| `@` | Complete a file path (inserts the path, not the contents) |
| PageUp / PageDown | Scroll the transcript |
| Alt+Shift+M / T / O / C | `/model`, `/thinking`, `/config`, `/context` (Command+Shift on macOS) |

## Core Architecture

### 1. **AI Model Integration**
- **Selected Model**: mistral-medium-3-5 (as configured in your setup)
- **Role**: The AI brain that processes your requests, generates code, and provides intelligent responses
- **Capabilities**: Code generation, analysis, debugging, explanation, and automation

### 2. **Tool System**
Lunar provides a set of built-in tools that the AI can use to interact with your development environment:

#### Available Tools:
- **`read`**: Read file contents (replaces cat/sed)
- **`write`**: Create or overwrite files
- **`edit`**: Modify files by replacing specific text
- **`bash`**: Execute bash commands in the current directory

These tools allow the AI to:
- Read and understand your existing codebase
- Create new files and modify existing ones
- Run commands and scripts
- Interact with your development environment

### 3. **Project Management**
- Uses **uv** as the package manager (as specified in AGENTS.md)
- Relies on **pyproject.toml** for project configuration
- Supports Python 3 (python3) as the primary language

## Workflow Process

### Step 1: Request Processing
1. You submit a request or command
2. Lunar's harness receives and parses your input
3. The AI model (mistral-medium-3-5) analyzes your request

### Step 2: Intent Understanding
- The AI determines what you're trying to accomplish
- Identifies if tools are needed to fulfill the request
- Plans the sequence of actions required

### Step 3: Tool Execution
- If tools are needed, Lunar:
  1. Selects the appropriate tool(s)
  2. Constructs the tool call with proper parameters
  3. Executes the tool in your environment
  4. Captures the output (stdout, stderr, exit status)

### Step 4: Response Generation
- The AI processes tool outputs
- Generates a human-readable response
- May include code, explanations, or next steps
- Returns the response to you

### Step 5: Data Logging
- Records the interaction in `~/.lunar/`
- Stores tool calls, performance metrics, and session data
- Maintains history for future reference

## Example Workflow

When you asked to "create hello.py that prints 'welcome to lunar' and run it":

1. **AI Analysis**: Understood you wanted a Python file created and executed
2. **Tool Selection**: Chose the `write` tool to create the file
3. **File Creation**: Used `write` with path "hello.py" and content `print("welcome to lunar")`
4. **Execution**: Used the `bash` tool to run `python3 hello.py`
5. **Output**: Captured "welcome to lunar" and returned it to you
6. **Logging**: Saved the interaction data to `~/.lunar/`

## Key Features

### Context Awareness
- Maintains conversation context across multiple requests
- Remembers previous actions and file states
- Understands project structure and dependencies

### Safety Mechanisms
- **Read-only by default**: Won't modify files without explicit instruction
- **Confirmation prompts**: For potentially destructive actions
- **Error handling**: Graceful handling of tool failures
- **Validation**: Checks file paths and parameters before execution

### Performance Optimization
- **Caching**: Stores frequently accessed data
- **Parallel execution**: Can run multiple tools simultaneously when appropriate
- **Resource management**: Efficient use of system resources

## Configuration

Lunar respects project-specific configurations:

- **AGENTS.md**: Contains project-specific instructions (like "Python is python3" and "Always use uv and pyproject.toml")
- **pyproject.toml**: Project metadata and dependencies
- **`~/.lunar/control/init.lua`**: Lunar's own settings: models, providers and defaults (copy below)

### Current `~/.lunar/control/init.lua`

Copied on 2026-12-19. The file holds no secret: `key_cmd` reads the Mistral key from a separate
file when Lunar needs it. If you change the real file, update this copy.

```lua
-- ~/.lunar/control/init.lua
-- Mistral through its OpenAI-style chat completions endpoint.
-- The key is read from a chmod 600 file by key_cmd; it is never stored here.
-- Model ids and context windows checked against GET /v1/models on 2026-12-18.
-- On assessment day, set defaults.model to the model the brief names.
return {
  models = {
    medium = { id = "mistral-medium-3-5", window = 262144, api = "completions" },
    large  = { id = "mistral-large-4",    window = 1048576, api = "completions" },
    small  = { id = "mistral-small-2603", window = 262144, api = "completions" },
    code   = { id = "codestral-2508",     window = 256000, api = "completions" },
  },

  providers = {
    mistral = {
      base_url = "https://api.mistral.ai/v1",
      key_cmd  = "cat ~/.config/mistral/api_key",
      models   = { "medium", "large", "small", "code" },
    },
  },

  defaults = { provider = "mistral", model = "medium" },
}
```

### Stack references: the `stack` table

Your `init.lua` above has no `stack`. You add one when a task spans several repositories, for
example an API in one repo and the web UI that calls it in another. The `price-bug` tutorial uses
this snippet:

```lua
-- shop-api/.lunar/init.lua  (a project config, not ~/.lunar/control/init.lua)
return {
  stack = {
    components = {
      api = { location = ".",           notes = "Checkout API and price calculation" },
      web = { location = "../shop-web", notes = "Checkout UI that displays API prices" },
    },
  },
}
```

#### What it does

A stack is a **list of addresses**, not a way to load code. It tells the model which other
repositories belong to the task, where they are and what each one is for. Lunar adds a short
section to the start of every conversation:

```text
# Stack

Repository references for tasks involving these components. Inspect only the components
relevant to the task; their contents are not included here.
- api: `/home/you/work/shop-api` — Checkout API and price calculation
- web: `/home/you/work/shop-api/../shop-web` — Checkout UI that displays API prices
```

That's all the model gets: names, absolute paths and notes. **No file from any component is read
automatically.** There's no repository scanning and no task routing. When a task needs a
component, the model uses its normal tools (`read`, `bash`) on that path, just as it would for any
other path you named. Without a stack, you'd have to tell it in every prompt that the UI is in
`../shop-web`.

The stack gives no extra access, either. Lunar's tools can already reach any path your user can.
The stack only tells the model where to look. Anything it then reads from a component is sent to
Mistral like any other file, so never list a folder that holds secrets (such as `~/.config`) as a
component.

#### How it works, step by step

1. **Where to put it.** It can go in your own `~/.lunar/control/init.lua`, which applies
   everywhere, or in a project's `.lunar/init.lua`, which applies to that project only. A stack
   usually belongs to one project, so the project file is the normal place. Both files return
   **one table**. A bare `stack = { … }` stops Lunar with `init.lua must return a table`.
2. **Which project file loads.** At startup Lunar runs your own file, then `.lunar/init.lua` in
   the current directory. If there's none, it tries the **immediate parent** only, never higher.
   So start Lunar from the project folder (here `shop-api`).
3. **Merging.** Project `models` and `providers` replace your entries with the same key, and
   project `defaults` replaces yours only if it is set. A project file that holds only `stack`
   therefore keeps your Mistral setup unchanged. Don't copy `models`, `providers` or `defaults`
   into it. For the stack, a project component replaces your component **with the same name**,
   and your other components stay.
4. **Component fields.** Each entry in `components` is `name = { location = "...", notes = "..." }`.
   `location` is required and must be a non-empty string. `notes` is optional. Write notes for
   the model: say what lives there and how it relates to the other components.
5. **Path resolution.**
   - A relative path in a project file resolves from the folder that **contains** `.lunar`, so
     `"."` is `shop-api` and `"../shop-web"` is its sibling.
   - A relative path in your own file resolves from `~/.lunar/control/`, which is rarely what you
     want. Use `~/` or absolute paths there.
   - `~/` expands from `$HOME`, and absolute paths stay as they are.
   - Paths are made absolute but not tidied, so `..` stays in the path, as shown above.
   - Lunar runs inside WSL, so use **WSL (Linux) paths**: `~/work/shop-web` or
     `/home/seanr/...`. For a repo on a Windows drive, use `/mnt/c/Users/seanr/...`. Never use
     `C:\...`: on Linux that isn't an absolute path, so Lunar silently attaches it to the project
     folder, giving something like `/home/seanr/work/shop-api/C:\Users\...`.
6. **No path checks.** Paths don't have to exist, and Lunar doesn't check them. A typo shows up
   only as a wrong path in `/context`, or as failed reads later.
7. **When it's read.** Only at startup and when the config reloads, never on each prompt. After
   editing, quit and restart Lunar from the project folder. Or run `/config` and close the editor:
   that reloads both files.
8. **Order and size.** Components are listed in alphabetical order by name. The section counts
   toward the startup prompt budget (`LUNAR_PROMPT_BUDGET`, 16000 by default) together with
   `AGENTS.md`, `CONTEXT.md` and skill summaries. Lunar warns at startup if the total is over the
   budget.
9. **Errors stop Lunar before it starts.** If `stack` or `components` isn't a table, a component
   isn't a named table, a name or `location` is empty, or `notes` isn't a string, Lunar names the
   component in the error and doesn't start.

#### Checking it

```text
/context       # the Stack section as the model sees it
/context raw   # the exact text sent
```

Check every path there before asking Lunar to compare repositories.

A project `.lunar/init.lua` is Lua code that Lunar runs on startup, so read it before you start
Lunar in a repository you didn't set up.

Source: Lunar's `docs/stacks.md`, `CONTEXT.md` and `src/stack.rs` in the local checkout at
`~/.cargo/git/checkouts/lunar-*/60c387c`, read on 2026-12-19.

## Development Environment Integration

### File System Access
- Can read, write, and modify files in your project directory
- Respects .gitignore patterns
- Understands project structure

### Command Execution
- Executes bash commands in the context of your project directory
- Captures both stdout and stderr
- Returns exit codes and execution times

### Language Support
- **Primary**: Python 3 (python3)
- **Project Management**: uv and pyproject.toml
- **Extensible**: Can work with other languages via bash commands

## Data Flow

```
User Request
    ↓
Lunar Harness (Input Processing)
    ↓
AI Model (mistral-medium-3-5)
    ↓
Tool Selection & Planning
    ↓
Tool Execution (read/write/edit/bash)
    ↓
Output Processing
    ↓
Response Generation
    ↓
User Response + Data Logging (to ~/.lunar/)
```

## Best Practices

1. **Be specific**: Clear, detailed requests yield better results
2. **Use incremental steps**: Break complex tasks into smaller requests
3. **Review changes**: Always check file modifications before committing
4. **Leverage context**: Reference previous actions for continuity
5. **Check logs**: Use `~/.lunar/` data for debugging or analysis

## Limitations

- **No internet access**: Cannot fetch external resources unless explicitly configured
- **Sandboxed execution**: Tools run in your environment with your permissions
- **Model limitations**: Bound by the capabilities of mistral-medium-3-5
- **No persistent memory**: Context is maintained per session but not indefinitely

## Advanced Usage

### Chaining Commands
You can chain multiple operations in a single request:
- "Create a Python file, add a function, and test it"
- "Read this file, modify it, and save the changes"

### Project Management
- Initialize new projects with specific tools
- Manage dependencies via uv
- Configure project settings through pyproject.toml

### Debugging
- Check `~/.lunar/` for tool call history
- Review stderr outputs for errors
- Use the `read` tool to inspect files mid-conversation

## Troubleshooting

If something goes wrong:
1. Check the exact error message returned
2. Review the tool call in `~/.lunar/`
3. Verify file paths and permissions
4. Try breaking the request into smaller steps
5. Check if the required tools are available in your environment

## Adding an OpenAI API key for embeddings

Projects such as `rag-tutorial-1/workspace-2/pdf-rag` use OpenAI only to embed documents. Lunar
itself keeps using Mistral, and nothing below changes `init.lua`.

The key goes in the same place as the Mistral key: a file **outside the repo** that only you can
read. Each command that needs the key gets it for that command only.

### Why not a `.env` file in the repo?

`.env` files are git-ignored here, so the key wouldn't be committed. The bigger risk is Lunar.
Its `read` and `bash` tools run with your permissions, and **everything the agent reads is sent to
Mistral** as part of the conversation. A `.env` in the project folder is one `read .env` away. So
is an `OPENAI_API_KEY` exported in `~/.bashrc`: the agent's `bash` tool inherits it, and `env`
would print it. Keeping the key outside the repo and out of your shell profile means the agent
only sees it if it deliberately reads that file.

### 1. Create the key

1. In the OpenAI dashboard, create a **project** key for this work only, not your default key.
2. If the dashboard offers restricted permissions, allow only what embeddings need. Set a monthly
   budget or usage limit on the project.
3. Copy the key. You'll paste it once, in step 2.

### 2. Store it in a private file

Run this in a WSL terminal. The key is never shown on screen and never saved in your shell
history:

```bash
install -d -m 700 ~/.config/openai
( umask 077
  read -rsp 'Paste OpenAI key, then press Enter: ' k; echo
  printf '%s\n' "$k" > ~/.config/openai/api_key
  unset k )
```

Check it without printing it:

```bash
stat -c '%a %n' ~/.config/openai ~/.config/openai/api_key   # expect 700 and 600
wc -c < ~/.config/openai/api_key                            # expect well over 100
gitleaks dir ~/.config/openai/api_key --redact --no-banner \
  --report-format json -r - | grep -o '"RuleID": *"[^"]*"' # expect "openai-api-key"
```

The last line uses gitleaks to confirm the file holds an OpenAI-shaped key, with the key itself
redacted. If it prints nothing, the paste went wrong: run step 2 again.

### 3. Use it, one command at a time

Give the key only to the command that needs it:

```bash
cd ~/python-programs-linux/lunar-harness-my-local-copy/rag-tutorial-1/workspace-2/pdf-rag
OPENAI_API_KEY="$(< ~/.config/openai/api_key)" uv run pdf-rag ingest
```

The variable exists only while that command runs. Your history records the `$(< …)` text, not
the key.

To avoid typing that each time, make a small wrapper once:

```bash
cat > ~/.local/bin/with-openai <<'EOF'
#!/usr/bin/env bash
# Run one command with OPENAI_API_KEY set from ~/.config/openai/api_key.
# The key exists only in that command's environment, never in the caller's shell.
set -euo pipefail
key_file="$HOME/.config/openai/api_key"
if [[ $# -eq 0 ]]; then
  echo "usage: with-openai COMMAND [ARGS...]" >&2
  exit 2
fi
if [[ ! -s "$key_file" ]]; then
  echo "with-openai: $key_file is missing or empty" >&2
  exit 1
fi
OPENAI_API_KEY="$(< "$key_file")" exec "$@"
EOF
chmod 700 ~/.local/bin/with-openai
```

The `-s` check makes a missing or empty key file fail here, instead of passing an empty key to the
command.

Then:

```bash
with-openai uv run pdf-rag ingest
with-openai uv run pdf-rag ask "what are the payment terms?"   # also needs ANTHROPIC_API_KEY
```

pdf-rag's keyword-only search (v1.1) doesn't need the key, so run it without the wrapper.

### 4. Reading it in Python

**Where the environment variable comes from.** "Read the key from the environment" doesn't mean
you export it in your shell. Every process has its own environment, and a child starts with a copy
of its parent's. `with-openai` sets `OPENAI_API_KEY` only for the command it starts, so the Python
code that runs inside that command is the only thing holding the key:

```text
your shell / Lunar's shell          no OPENAI_API_KEY
  └─ with-openai uv run pdf-rag ingest
       reads ~/.config/openai/api_key
       └─ uv run pdf-rag ingest        OPENAI_API_KEY set here only
            └─ require_openai_key()    finds it, wraps it in SecretStr
     command exits                     the variable is gone
```

Lunar sees the text `with-openai uv run pdf-rag ingest`. That text doesn't contain the key, and
neither does Lunar's own environment.

**The code.** Code reads the key from the environment, never from a file path, a `.env` file or a
literal string. It holds the key as a pydantic `SecretStr`, which shows as `**********` when
printed or logged, and stops at once with a message naming the fix when the key is missing. The
full, tested module is
[`agent-setup/settings.py`](../../agent-setup/settings.py). Copy it to `src/<pkg>/settings.py`:

```python
from typing import Annotated

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MISSING_KEY_MESSAGE = (
    "OPENAI_API_KEY is not set. Rerun the SAME command prefixed with `with-openai`, "
    "for example: `with-openai uv run pdf-rag ingest`.\n"
    "Do not read ~/.config/openai/api_key, create a .env file, or export the key."
)


class OpenAISecrets(BaseSettings):
    # No env_file: a .env file is ignored, so it cannot stand in for the wrapper.
    model_config = SettingsConfigDict(extra="ignore", frozen=True)

    openai_api_key: Annotated[SecretStr, Field(min_length=1)]  # from OPENAI_API_KEY

    @field_validator("openai_api_key")
    @classmethod
    def _not_blank(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            msg = "OPENAI_API_KEY is blank"
            raise ValueError(msg)
        return value


def require_openai_key() -> SecretStr:
    try:
        return OpenAISecrets().openai_api_key
    except ValidationError:
        raise SystemExit(MISSING_KEY_MESSAGE) from None
```

Call `require_openai_key()` as the **first line** of every command that needs the key (`ingest`,
`ask`), before any other work, and unwrap it with `.get_secret_value()` only where it's handed to
the client. Don't call it in commands that don't need OpenAI, such as keyword-only search, so they
keep working without the wrapper. `langchain_openai.OpenAIEmbeddings` would read
`OPENAI_API_KEY` by itself, but only when it first embeds something, which can be halfway through
an ingest and comes with a confusing error. The explicit call fails before anything runs.

Tests never use the real key. When a test needs one, use a fake that keeps OpenAI's shape and
contains `FAKEFAKEFAKE` (for example `sk-proj-…FAKEFAKEFAKE…`), and set it with
`monkeypatch.setenv`. The gitleaks hooks let these fakes through and block real keys. Give every
command that needs the key a test that runs `monkeypatch.delenv("OPENAI_API_KEY", raising=False)`
and expects `SystemExit`, so nobody can move the check below real work without a test failing.
The guide below has the full test file.

### 5. Make Lunar use `with-openai`

Lunar is a weak agent, and telling it to use the wrapper won't reliably work. What you can
control is what happens when it forgets: the wrong path fails at once with an error that names the
right command, and the right path is the only one that works.

**Fail fast when the key is missing.** That is `require_openai_key()` from step 4. Run without the
wrapper, the command exits with code 1 before doing any work and prints:

```text
OPENAI_API_KEY is not set. Rerun the SAME command prefixed with `with-openai`, for example: `with-openai uv run pdf-rag ingest`.
Do not read ~/.config/openai/api_key, create a .env file, or export the key.
```

The error output is the one place a weak agent reliably looks, so it carries the instruction. The
"do not" line matters because the likeliest wrong fix is for the agent to go and find the key.

**Make the wrong fixes unavailable.**

- No `.env` fallback: `OpenAISecrets` has no `env_file`, so a `.env` file does nothing. The root
  `.gitignore` and gitleaks also cover a stray one.
- No file-path fallback: the Python code never reads `~/.config/openai/api_key` itself. Such a
  fallback would work without the wrapper and leave key-reading code for the agent to copy.
- The wrapper refuses a missing or empty key file (step 3), so a bad setup fails in the wrapper
  instead of passing an empty key along.

**Make the right command the easy one.** An agent follows what it can see. Put the exact commands
where Lunar looks first:

- In the project's `AGENTS.md`: "Commands that need OpenAI: `with-openai uv run pdf-rag
  ingest|ask`. If you see 'OPENAI_API_KEY is not set', rerun the same command with that prefix.
  Never read `~/.config`."
- Optionally, a `justfile` recipe or script per command (for example `just ingest`), so Lunar has
  one short command to run and nothing to assemble.

**Check it by hand once**, from a shell without the key:

```bash
[ -z "${OPENAI_API_KEY-}" ] && echo clean            # expect: clean
uv run pdf-rag ingest; echo "exit=$?"                # expect: the message, exit=1
with-openai uv run pdf-rag ingest; echo "exit=$?"    # expect: it runs, exit=0
```

**What this can't do.** Nothing stops Lunar from running the bare command. It can only fail when it
does. An agent that ignores the message and starts reading files is something you catch by
watching its tool calls (step 6). A hard block needs a deny rule in the agent itself, like the
`Read(~/.config/**)` deny in `agent-setup/.claude/settings.json` for Claude Code. Use Lunar's
equivalent if it has one.

The same setup, written as a standalone guide for any project, is
[`agent-setup/running-commands-with-the-openai-api-key.md`](../../agent-setup/running-commands-with-the-openai-api-key.md).

### 6. Keep Lunar away from it

- Don't run Lunar from a shell where `OPENAI_API_KEY` is set. Check with
  `[ -z "${OPENAI_API_KEY-}" ] && echo clean`.
- When Lunar needs to run something that uses the key, have it call `with-openai …`. The key then
  goes to the child process and never into the conversation.
- Watch Lunar's tool calls. Stop any `read` or `cat` of `~/.config/openai/api_key`, and any
  `env` or `printenv` while the key is set.
- Consider adding this line to the project's `AGENTS.md`: "Never read files under `~/.config/`
  and never print environment variables."

### 7. Commit protection

- `.env` and `.env.*` are in the root `.gitignore`, so a stray `.env` is never staged.
- gitleaks commit hooks are set up in this repo and in `rag-tutorial-1/workspace-2/pdf-rag`
  (added 2026-12-19). They block any commit, or commit message, containing an OpenAI-shaped key.
  Hooks live in each repo's local `.git/config`, so a fresh clone or a new `workspace-*` copy
  needs the setup script again. Check with:
  `bash ~/.claude/skills/gitleaks/scripts/setup-gitleaks-hooks.sh --check-only`
- Never commit with `--no-verify`. It skips the secret scan.

### 8. If the key leaks

1. Revoke it in the OpenAI dashboard right away. Deleting the file or the commit is not enough.
2. Create a new key and run step 2 again. The redirect replaces the old file.
3. If it was committed, run `gitleaks git . --redact --no-banner` to find where, and decide
   whether to rewrite history. The revoked key is harmless either way.
4. If Lunar read it, assume Mistral received it, and treat it as leaked.

## Summary

Lunar works by:
1. Taking your natural language requests
2. Using AI to understand intent
3. Selecting and executing appropriate tools
4. Processing results and providing responses
5. Logging data for future reference

It's designed to be a powerful, safe, and efficient development companion that understands both your requests and your development environment.

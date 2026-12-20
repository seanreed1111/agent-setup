# AGENTS.md for weak coding agents (branch: agents-md-v2)

A single `AGENTS.md` file that keeps smaller, less reliable coding agents on a tight, test-first loop in a Python project, with a human sign-off on what each feature should do before any code is written.

## Why this exists

Weaker coding agents tend to wander: they misread what was asked, change too much at once, skip tests, game tests to get green, and say "done" without checking. This version adds a checkpoint at the start: the agent first writes down the expected behavior in plain English that a non-programmer can read, and a human approves it. Only then does the agent write failing tests and, after that, the code. Whenever something is unclear, the agent stops and asks instead of guessing.

## What's in this branch

| File | What it is |
|---|---|
| `AGENTS.md` | The agent instructions (this branch's version). |
| `AGENT-SETUP-README.md` | This file. |
| `writing-docker-compose-files-with-protected-secrets.md` | How to write modern Docker Compose files with secrets kept out of images, env vars and git, built up from one container to a five-container stack. |
| `building-async-fastapi-backends.md` | How to build a small, well-structured async FastAPI backend: fixed layout, lifespan and dependencies, httpx2, and HTTP tests from feature files. |
| `create-gherkin-features.md` | Step 1 of the feature flow: how to write a Gherkin feature file, check it, and get the human's approval. Stops at approval. |
| `writing-pytest-tests-from-gherkin-features.md` | Step 2 of the feature flow: how to turn an approved feature file into strong plain pytest tests, with stubs, exact asserts and proof that every test fails first. |
| `gitleaks-install-instructions.md` | How to install gitleaks on WSL from the release binary and set it up to block secrets, with `FAKEFAKEFAKE` allowed in test values. |
| `python-exception-handling-best-practices.md` | How to raise, catch, chain, log and test errors in async code, and where domain errors become HTTP codes, with a worked example that passes the gate. |
| `running-commands-with-the-openai-api-key.md` | How to give the OpenAI API key to one command at a time with the `with-openai` wrapper, keep it away from the agent, and make commands fail fast with the fix when the wrapper is missing. |
| `settings.py` | The pydantic-settings module that guide uses: reads `OPENAI_API_KEY` from the environment only and exits with a fix message when it is missing. Copy it into `src/<pkg>/`. |

Nothing else: no other code, no `pyproject.toml`, no CI, no sample feature files.

## Tech stack at a glance

The AGENTS.md on this branch tells the agent to use these tools, at the versions it lists:

- **Python 3.12+**: the target language.
- **uv 0.11.32**: installs dependencies and runs every command (`uv run ...`), so the agent never calls `pip` or `python` directly.
- **ruff 0.17.8**: formatting and linting.
- **ty 1.5.0**: type checking.
- **pytest 9.2.0**: tests.

These four checks, run in order with zero errors and zero warnings, are the "gate" the agent must pass before every commit:

```bash
uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest --maxfail=1
```

## How this version works

AGENTS.md on this branch opens with six **Hard rules**, the first being the order of work: feature file, human approval, failing tests, code. It then has the same numbered sections as v1, with the loop extended:

1. **Restate** the task and its acceptance criteria.
2. **Feature file**: write `tests/features/<feature>.feature` with one `Scenario` per criterion, in plain `Given` / `When` / `Then` steps. No tests or code yet.
3. **Review**: show it to the human and wait for explicit approval.
4. **Red**: write `tests/test_<feature>.py` with one plain pytest test per scenario, each step copied as a comment above the code that does it. Missing functions get only a typed signature that raises `NotImplementedError`. Every test must fail because the behavior is missing, and the agent saves that failing output for its report.
5. **Green**, then the gate, size check, commit and report, as in v1.

Differences from v1:

- **Approval before tests**: a human-approved feature file comes before any test or code, and an approved feature file becomes off-limits.
- **No extra dependency**: feature files are only read by people and turned into plain pytest tests by hand, so nothing like pytest-bdd is needed.
- **Feature files count** toward the 3-file / 150-line size limit.
- **Proof of red**: the report includes the failing test output from before any code was written.
- **A worked example** of a feature file and the pytest module written from it.

## How to use it

There's no `pyproject.toml` on this branch. AGENTS.md expects one that pins the tools above and turns on strict ruff, ty and pytest settings, so set up a new project like this (tested with uv 0.11.32):

1. Create the project with a `src/` layout, on Python 3.12:

   ```bash
   uv init --package --python 3.12 my-app
   cd my-app
   ```

2. Add the pinned dev tools:

   ```bash
   uv add --dev pytest==9.2.0 ruff==0.17.8 ty==1.5.0
   ```

3. Copy this branch's `AGENTS.md` into the project root.

4. Remove the generated hello-world, because its `print` fails the lint. Delete the `[project.scripts]` table from `pyproject.toml`, then empty the package file:

   ```bash
   : > src/my_app/__init__.py
   ```

5. Paste the strict tool settings below at the end of `pyproject.toml`.

6. Add one smoke test, because pytest fails when it finds no tests. Save this as `tests/test_smoke.py`:

   ```python
   import importlib


   def test_package_imports_when_installed() -> None:
       assert importlib.import_module("my_app").__name__ == "my_app"
   ```

7. Run the gate. It should end with `1 passed`:

   ```bash
   uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest --maxfail=1
   ```

8. Point your coding agent at the project. Agents that read `AGENTS.md` pick it up on their own; for others, tell the agent to read it before every task.

<details>
<summary>Strict tool settings for <code>pyproject.toml</code> (step 5)</summary>

```toml
# ---------------------------------------------------------------- ruff ----
[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
# Strategy: everything on, then a short list of justified ignores.
# Chosen over a curated set because weak agents exploit any gap; with ALL the
# only way to relax a rule is an edit to this file, which AGENTS.md forbids.
select = ["ALL"]
ignore = [
    "COM812",  # trailing commas: conflicts with `ruff format` (ruff docs)
    "ISC001",  # implicit string concat: conflicts with `ruff format` (ruff docs)
    "D203",    # incompatible with D211 (no blank line before class docstring)
    "D213",    # incompatible with D212 (summary on first docstring line)
    "D100",    # module docstrings: noise for small modules
    "D104",    # package __init__ docstrings: same reason
    "D105",    # magic-method docstrings: __eq__ etc. are self-describing
    "D107",    # __init__ docstrings: document the class instead
    "CPY001",  # per-file copyright headers: the repo LICENSE file covers it
]

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = [
    "S101",     # pytest uses bare assert
    "PLR2004",  # literal expected values are fine in tests
    "D",        # test names are the documentation
    "INP001",   # tests/ is not a package
]

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.ruff.lint.flake8-tidy-imports]
ban-relative-imports = "all"

[tool.ruff.lint.flake8-tidy-imports.banned-api]
"typing.cast".msg = "Narrow the type with isinstance (raise on mismatch); do not cast."

# ------------------------------------------------------------------ ty ----
[tool.ty.environment]
python-version = "3.12"

[tool.ty.rules]
# Every rule is an error, including rules that are off or warn-only by
# default (unsound-return, unsound-assignment, possibly-missing-attribute,
# missing-override-decorator, non-exhaustive-match, deprecated, ...).
all = "error"

[tool.ty.analysis]
# `# type: ignore` stops working. The only suppression is
# `# ty: ignore[rule-name]`, and a bare `# ty: ignore` is itself an error
# (blanket-ignore-comment). Unused suppressions are errors too.
respect-type-ignore-comments = false

[tool.ty.terminal]
error-on-warning = true

# -------------------------------------------------------------- pytest ----
[tool.pytest]
# pytest 9 reads this native-TOML table.
# strict = strict_config + strict_markers + strict_xfail + strict_parametrization_ids
strict = true
testpaths = ["tests"]
addopts = ["-ra", "--import-mode=importlib"]
filterwarnings = ["error"]  # any warning fails the run
```

</details>

## Branches in this repo

This repo has no `main`. Each branch holds one version of the same AGENTS.md, and the branch name is how you tell them apart:

- `agents-md-v0`: a rules list with a red/green test loop.
- `agents-md-v1`: v0 reorganized around a short "Hard rules" block, with less repetition of what the tools already enforce.
- `agents-md-v2`: v1 plus a plain-language feature file that a human approves before any tests or code are written.

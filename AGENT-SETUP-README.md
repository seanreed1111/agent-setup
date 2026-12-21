# AGENTS.md for weak coding agents

A single `AGENTS.md` file that keeps smaller, less reliable coding agents on a tight, test-first loop in a Python project, with a human sign-off on what each feature should do before any code is written.

## Why this exists

Weaker coding agents tend to wander: they misread what was asked, change too much at once, skip tests, game tests to get green, and say "done" without checking. This version adds a checkpoint at the start: the agent first writes down the expected behavior in plain English that a non-programmer can read, and a human approves it. Only then does the agent write failing tests and, after that, the code. Whenever something is unclear, the agent stops and asks instead of guessing.

## What's in this repo

| File | What it is |
|---|---|
| `AGENTS.md` | The agent instructions. |
| `AGENT-SETUP-README.md` | This file. |
| `skills/README.md` | Index of the skills and how an agent reads them. |
| `skills/writing-docker-compose-files-with-protected-secrets/` | How to write modern Docker Compose files with secrets kept out of images, env vars and git, built up from one container to a five-container stack. |
| `skills/building-async-fastapi-backends/` | How to build a small, well-structured async FastAPI backend: fixed layout, lifespan and dependencies, httpx2, and HTTP tests from feature files. |
| `skills/create-gherkin-features/` | Step 1 of the feature flow: how to write a Gherkin feature file, check it, and get the human's approval. Stops at approval. |
| `skills/writing-pytest-tests-from-gherkin-features/` | Step 2 of the feature flow: how to turn an approved feature file into strong plain pytest tests, with stubs, exact asserts and proof that every test fails first. |
| `skills/steps-log-and-decisions-log/` | How to set up and keep `docs/steps_log.md` and `docs/DECISIONS.md`: skeletons, status and prose rules, clickable contents lists with a script that rebuilds them, and the step sizing rules. |
| `skills/gitleaks-install-instructions/` | How to install gitleaks on WSL from the release binary and set it up to block secrets, with `FAKEFAKEFAKE` allowed in test values. |
| `skills/python-exception-handling-best-practices/` | How to raise, catch, chain, log and test errors in async code, and where domain errors become HTTP codes, with a worked example that passes the gate. |
| `skills/running-commands-with-the-openai-api-key/` | How to give the OpenAI API key to one command at a time with the `with-openai` wrapper, keep it away from the agent, and make commands fail fast with the fix when the wrapper is missing. |
| `skills/running-commands-with-the-mistral-api-key/` | The same setup for the Mistral API key: the `with-mistral` wrapper and a `settings.py` that reads `MISTRAL_API_KEY` from the environment only. |
| `skills/running-uv-commands-with-api-keys/` | For the agent: which wrapper to put in front of a `uv` command that needs the OpenAI key, the Mistral key or both, and what to do when one is missing. |
| `skills/planning-build-steps-from-requirements/` | A prompt-as-skill that turns a requirements document into an ordered execution sequence of small steps. Writes no code. |
| `skills/docling-ingestion-steps/` | The exact files for the rag-101 PDF ingestion stage (Docling conversion with a cache, chunking by section, folder ingestion), in three small cycles. |
| `skills/uv-project-setup/` | The owner's uv rules: `uv init` with Hatchling, Python 3.12+, src layout, tests inside `src/`, dependencies changed only through uv. |
| `skills/checking-installed-package-apis/` | For the agent: the installed `.venv` packages are the only APIs it may use, with one lookup command per question and what to do when a name or package is missing. |
| `skills/running-commands-with-the-openai-api-key/settings.py` | The pydantic-settings module that guide uses: reads `OPENAI_API_KEY` from the environment only and exits with a fix message when it is missing. Copy it into `src/<pkg>/`. |
| `skills/running-commands-with-the-mistral-api-key/settings.py` | The Mistral version of that module: reads `MISTRAL_API_KEY` from the environment only. Copy it into `src/<pkg>/`. |
| `skills/gitleaks-install-instructions/gitleaks.toml` | The gitleaks config that guide uses: gitleaks' built-in rules plus Mistral, other AI-provider and password rules, with `FAKEFAKEFAKE` test keys and Claude Code beta names allowed. Copy it to the repo root as `.gitleaks.toml`. |

The guides are agent-neutral skills, one folder each under `skills/` with a `SKILL.md` and frontmatter; see `skills/README.md`.

Also in the repo: `vectorstore.py`, a sample module the docling guide refers to, and two example `pyproject` files, `pyproject-small.toml` (the strict tool settings every guide assumes) and `pyproject-large.toml` (the same settings plus a banned-API list of old library calls). There is no CI and there are no sample feature files.

## Tech stack at a glance

AGENTS.md tells the agent to use these tools, each at the latest version on the day the project is created (never pinned by hand; `uv.lock` records the result):

- **Python 3.12+**: the target language.
- **uv**: installs dependencies and runs every command (`uv run ...`), so the agent never calls `pip` or `python` directly.
- **ruff**: formatting and linting.
- **ty**: type checking.
- **pytest**: tests.

These four checks, run in order with zero errors and zero warnings, are the "gate" the agent must pass before every commit:

```bash
uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest --maxfail=1
```

## How this version works

AGENTS.md opens with ten **Hard rules**, the first being the order of work: feature file, human approval, failing tests, code. It then has the same numbered sections as v1, with the loop extended:

1. **Restate** the task and its acceptance criteria.
2. **Feature file**: write `src/my_app/tests/features/<feature>.feature` with one `Scenario` per criterion, in plain `Given` / `When` / `Then` steps. No tests or code yet.
3. **Review**: show it to the human and wait for explicit approval.
4. **Red**: write `src/my_app/tests/test_<feature>.py` with one plain pytest test per scenario, each step copied as a comment above the code that does it. Missing functions get only a typed signature that raises `NotImplementedError`. Every test must fail because the behavior is missing, and the agent saves that failing output for its report.
5. **Green**, then the gate, size check, commit and report, as in v1.

Differences from v1:

- **Approval before tests**: a human-approved feature file comes before any test or code, and an approved feature file becomes off-limits.
- **No extra dependency**: feature files are only read by people and turned into plain pytest tests by hand, so nothing like pytest-bdd is needed.
- **Feature files count** toward the 5-file / 500-line size limit. The steps log, the decisions log and the issue tracker's export do not, and each cycle is, as a rule, one module and its tests.
- **Proof of red**: the report includes the failing test output from before any code was written.
- **A worked example** of a feature file and the pytest module written from it.

## How to use it

AGENTS.md expects a `pyproject.toml` that turns on the strict ruff, ty and pytest settings in [`pyproject-small.toml`](pyproject-small.toml). Use that file's `[tool.ruff]`, `[tool.ty]` and `[tool.pytest]` sections as they are. For a project that uses LangChain, FastAPI, Docling and similar libraries, take `pyproject-large.toml`'s settings instead; they add a `banned-api` list. Set up a new project like this (see the `uv-project-setup` skill for the full rules):

1. Create the project with a `src/` layout, on Python 3.12:

   ```bash
   uv init --package --build-backend hatch --python 3.12 my-app
   cd my-app
   ```

2. Run `date +%F`, then add the dev tools. `uv add` picks the latest versions; don't pin them:

   ```bash
   uv add --dev pytest ruff ty
   ```

3. Copy `AGENTS.md` and the whole `skills/` folder into the project root. AGENTS.md tells the agent to read `skills/*/SKILL.md`, so the guides must sit next to it as `skills/<name>/SKILL.md`.

4. Remove the generated hello-world, because its `print` fails the lint. Delete the `[project.scripts]` table from `pyproject.toml`, then empty the package file:

   ```bash
   : > src/my_app/__init__.py
   ```

5. Paste the strict tool settings below at the end of `pyproject.toml`. They are copied from `pyproject-small.toml`; if the two ever differ, the file wins.

6. Add one smoke test, because pytest fails when it finds no tests. Tests live inside the package, in a `tests/` folder next to the code they test, never in a top-level `tests/`. Create `src/my_app/tests/__init__.py` (empty) and save this as `src/my_app/tests/test_smoke.py`:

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
[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src"]
# Check first-party code only. Third-party code is resolved from .venv.
include = ["pyproject.toml", "src/**/*.py"]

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
"src/**/tests/**/*.py" = [
    "S101",     # pytest uses bare assert
    "PLR2004",  # literal expected values are fine in tests
    "D",        # test names are the documentation
]

[tool.ruff.lint.isort]
known-first-party = ["my_app"]

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.ruff.lint.flake8-tidy-imports]
ban-relative-imports = "all"

[tool.ruff.lint.flake8-tidy-imports.banned-api]
"typing.cast".msg = "Narrow the type with isinstance (raise on mismatch); do not cast."

# ------------------------------------------------------------------ ty ----
[tool.ty.environment]
python-version = "3.12"

[tool.ty.src]
include = ["src"]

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
testpaths = ["src"]
addopts = ["-ra", "--import-mode=importlib"]
filterwarnings = ["error"]  # any warning fails the run

# --------------------------------------------------------------- hatch ----
# Tests live inside src/ but never ship: keep them out of the wheel and sdist.
# (Same as in pyproject-small.toml.)
[tool.hatch.build.targets.wheel]
exclude = ["**/tests"]

[tool.hatch.build.targets.sdist]
exclude = ["**/tests"]
```

</details>

## Branches and versions

`master` is the default and only branch. It holds the current version, which grew out of earlier ones:

- **v0**: a rules list with a red/green test loop.
- **v1**: v0 reorganized around a short "Hard rules" block, with less repetition of what the tools already enforce.
- **v2** (now `master`): v1 plus a plain-language feature file that a human approves before any tests or code are written, and the task guides in `skills/`.

The old `agents-md-v0` to `agents-md-v3` branches were deleted on 2026-12-20.

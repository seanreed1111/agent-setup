# AGENTS.md for weak coding agents (branch: agents-md-v2)

A single `AGENTS.md` file that keeps smaller, less reliable coding agents on a tight, test-first loop in a Python project, with a human sign-off on what each feature should do before any code is written.

## Why this exists

Weaker coding agents tend to wander: they misread what was asked, change too much at once, skip tests, game tests to get green, and say "done" without checking. This version adds a checkpoint at the start: the agent first writes down the expected behavior in plain English that a non-programmer can read, and a human approves it. Only then does the agent write failing tests and, after that, the code. Whenever something is unclear, the agent stops and asks instead of guessing.

## What's in this branch

| File | What it is |
|---|---|
| `AGENTS.md` | The agent instructions (this branch's version). |
| `README.md` | This file. |

Nothing else: no code, no `pyproject.toml`, no CI, no sample feature files.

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

1. Copy `AGENTS.md` into the root of your Python project.
2. Make sure your project has a `pyproject.toml` that pins the tools above and holds their config (ruff rules, ty settings, pytest options). AGENTS.md assumes this file exists and that it bans things like `typing.cast`, `print` and `TODO`. No `pyproject.toml` is included on this branch.
3. Point your coding agent at the repo. Agents that read `AGENTS.md` pick it up on their own; for others, tell the agent to read it before every task.

## Branches in this repo

This repo has no `main`. Each branch holds one version of the same AGENTS.md, and the branch name is how you tell them apart:

- `agents-md-v0`: a rules list with a red/green test loop.
- `agents-md-v1`: v0 reorganized around a short "Hard rules" block, with less repetition of what the tools already enforce.
- `agents-md-v2`: v1 plus a plain-language feature file that a human approves before any tests or code are written.

---
name: uv-project-setup
description: Read this when you create a new Python project, or add, remove or upgrade a dependency, or change packaging, build, type-check or lint settings, in a uv-managed project. It gives the owner's uv rules: uv init with Hatchling, Python 3.12+, src layout, editable install, dependencies changed only through uv commands, latest versions looked up after checking the date, never `uv pip`. Skip it for tasks that touch no packaging or dependencies.
---

# uv project setup

These are the owner's rules for every Python project. Follow all of them. If a rule blocks you, stop and ask.

## Hard rules

1. Start every new project with `uv init`, never a hand-written `pyproject.toml`:

   ```bash
   uv init --package --build-backend hatch --python 3.12 <name>
   ```

2. Never add or edit dependencies by hand. `[project] dependencies`, `[dependency-groups]` and `[project.optional-dependencies]` change only through uv:

   ```bash
   uv add <pkg>                      # runtime dependency
   uv add --dev <pkg>                # dev dependency
   uv add --group <name> <pkg>       # other dependency group
   uv add --optional <extra> <pkg>   # optional extra
   uv remove <pkg>
   ```

   Everything else in `pyproject.toml` may be edited by hand: `[tool.*]` sections (ruff, ty, pytest, hatch, uv), `[build-system]`, `[project.scripts]` and project metadata.
3. Never use `uv pip` or `pip`. To inspect, use `uv tree`, or `uv run python -c "import <pkg>; print(<pkg>.__file__)"`.
4. Run everything through `uv run` (`uv run pytest`, `uv run ruff check`, `uv run ty check`). Never call `python`, `pytest`, `ruff` or `ty` directly.
5. Never use setuptools: no `setuptools` build backend, no `setup.py`, no `[tool.setuptools]`.
6. Never use mypy: no dependency, config, CI step or pre-commit hook. Type-check with `ty`.
7. Target Python 3.12 or newer everywhere: `requires-python = ">=3.12"`, venvs, Docker base images and CI.

## Before you install or add anything

1. Get today's date from the shell: `date +%F`. Do not trust the date in your context or your training knowledge.
2. Install the latest version available on that date. Look up the current version from the index (`uv add <pkg>` resolves the latest; `uv pip` is banned, so check with `uv tree --outdated` after, or the package's page on PyPI).
3. Do not pin an old version from memory. Pin or cap a version only for a verified compatibility reason, and say why in your report.

## Build backend

`[build-system]` must read:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Tests live inside `src/` (see Tests below) but must never ship. These excludes keep them out of build artifacts:

```toml
[tool.hatch.build.targets.wheel]
exclude = ["**/tests"]

[tool.hatch.build.targets.sdist]
exclude = ["**/tests"]
```

## Layout and installing

- Use the src layout: all code under `src/<pkg>/`, one installed package, no flat layout.
- Install the project into its virtual env as an editable package with `uv sync`. Add `[tool.uv] package = true` where the project needs it to be explicit.
- Every import in code and tests is absolute and names the installed package (`from <pkg>.core.models import X`). No relative imports, no `sys.path` edits, no running modules by file path. Enforce it with ruff:

  ```toml
  [tool.ruff.lint.flake8-tidy-imports]
  ban-relative-imports = "all"
  ```

## Tests

Never make a top-level `tests/` folder. Tests live in a `tests/` subfolder inside `src/<pkg>/`, as close as possible to the code they test:

```
src/<pkg>/core/models.py
src/<pkg>/core/tests/__init__.py
src/<pkg>/core/tests/test_models.py
src/<pkg>/core/tests/bdd/__init__.py
src/<pkg>/core/tests/bdd/features/<name>.feature
src/<pkg>/core/tests/bdd/steps/__init__.py
```

- Plain pytest goes in `<module folder>/tests/`. pytest-bdd tests go in `tests/bdd/`, feature files in `tests/bdd/features/`, step definitions in `tests/bdd/steps/`. Do the same for every package, nested ones included.
- Every `tests/`, `bdd/` and `steps/` folder is a package (`__init__.py`).
- Bind a feature file with `scenarios("features/<name>.feature")`, relative to the test module.
- Support used by several packages (fakes, builders, common steps, cross-package features) lives in the lowest package that contains all its users, usually `src/<pkg>/tests/`.
- Create these folders as part of the work. The hatch `exclude = ["**/tests"]` rules above keep them out of the wheel and sdist.

## Tool config

Use the `[tool.ruff]`, `[tool.ty]` and `[tool.pytest]` sections of [`pyproject-small.toml`](../../pyproject-small.toml) as they are, at the end of `pyproject.toml`. That file is the source of truth; do not retype the settings from memory. In short:

- **ruff:** `select = ["ALL"]` with a short list of justified ignores, `line-length = 100`, `src = ["src"]`, `ban-relative-imports = "all"`, `typing.cast` banned, and test files (`src/**/tests/**/*.py`) excused from `S101`, `PLR2004` and `D`.
- **ty:** `[tool.ty.rules] all = "error"` (the strictest it allows), `respect-type-ignore-comments = false`, `error-on-warning = true`.
- **pytest:** the native `[tool.pytest]` table (pytest 9), not `[tool.pytest.ini_options]`: `strict = true`, `testpaths = ["src"]`, `addopts = ["-ra", "--import-mode=importlib"]`, `filterwarnings = ["error"]`. Leave `bdd_features_base_dir` unset.

The file already limits ruff and ty to first-party code (`include = ["pyproject.toml", "src/**/*.py"]`, `known-first-party`, `[tool.ty.src] include = ["src"]`); third-party code is resolved from `.venv` and never checked. Change `known-first-party = ["workspace"]` to the project's package name.

For a project that uses LangChain, FastAPI, Docling and similar libraries, use [`pyproject-large.toml`](../../pyproject-large.toml) instead: the same settings plus a `banned-api` list of old library calls.

Check the current ty docs for the available rules and options rather than guessing.

## New `.gitignore`

Every new `.gitignore` starts as an exact copy of `~/.claude/templates/gitignore/python.gitignore`. If it does not exist, say so and stop; never write one from memory. Add project-specific entries only at the end, below the template's "Project-specific entries" line. After creating it, run `git check-ignore -v <path>` on each of these, one path per call, and fix any that are ignored: `uv.lock`, `.python-version`, `pyproject.toml`, `.env.example`, `.vscode/settings.json`, the tests, and the project's own data files.

## Verify after setup or a layout change

Run these and report the output:

```bash
uv sync
uv tree
uv run python -c "import <pkg>; print(<pkg>.__file__)"   # path must be under src/
uv run pytest                                            # finds the tests
uv build                                                 # wheel and sdist contain no tests/ folders (check with: unzip -l dist/*.whl; tar tzf dist/*.tar.gz)
```

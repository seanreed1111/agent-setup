# AGENTS.md

Rules for coding agents in this repo. Read all of it before every task.

Task guides live in `skills/<name>/SKILL.md`. Before a task, read only the frontmatter
(`name` and `description`) of each one, for example `head -5 skills/*/SKILL.md`, and open
the full guide only when its description matches your task. See `skills/README.md`.
If you are asked to plan a build from a requirements document, read
`skills/planning-build-steps-from-requirements/SKILL.md` first.

## Hard rules

1. Work in this order and never skip ahead: feature file, human approval, failing tests, code.
2. Tests always fail before code is written. Run them, confirm they fail because the
   behavior is missing, and keep that output for your report.
3. Get the full gate green before every commit. Fix the code, never the check.
4. Never change an approved feature file. Never edit, skip or delete a test you did not
   write in this cycle. Never write code that only exists to make a specific test pass.
5. Never edit an off-limits file (section 6) or add a suppression comment without a yes
   from the human. You may add or remove a dependency yourself, but only with `uv add` or
   `uv remove` (section 1), and you name it and say why in your report.
6. If anything is unclear, or a rule blocks you, stop and ask. Stopping is always allowed
   and never counts as failing.
7. Never read secret locations: `~/.config/`, `~/.ssh/`, `~/.aws/`, `~/.netrc`, `.env*`
   files. The one exception is `.env.example`: it is committed, holds no values, and may be
   read and edited (never put a real value in it). Never print environment variables: no `env`, `printenv`, `set`, `echo $NAME`,
   and no code that dumps `os.environ`. If you need a value from either, ask the human.
   For the OpenAI and Mistral API keys, use the wrappers in section 1 instead.
   Tools such as `uv` and `ruff` reading their own config is fine.
8. Always use the shell to find today's date (`date +%F`). Never rely on the date in your
   context or on your training knowledge. Do this before anything that needs a date, such
   as installing or adding a package, or writing a "verified on" date.
9. Your memory of a library's API is probably wrong for the version this repo uses. Most of
   what you learned is from older versions. Before you write or change code that calls a
   third-party package, look up its locked version and check every import and call against
   the installed source (section 5). Never write a third-party call from memory alone.
10. Never change a package's version to make your code fit. Make the code fit the locked
    version. If you think the version itself is the problem, stop and ask.
11. The packages installed in this repo's `.venv` are the only APIs you may use. Your only
    sources for what a package offers are the installed code, `uv run python -m pydoc` and
    `uv run python -c` (section 5). Never use web search, web docs, MCP doc tools, examples
    or memory for this. Only import:
    (a) the standard library, or
    (b) a package listed by `uv tree --depth 1` (a direct dependency).
    Never import a transitive dependency, and never import a package that is not installed.
    If you need one, stop and ask (section 3). Never `pip install` it, and never add it just
    to get an API that is missing. The `checking-installed-package-apis` skill has one
    command per lookup.

Starter Stack: Python 3.12+, uv, ruff, ty and pytest, each at the latest version on the day
the project is created. Versions are never pinned by hand: `uv.lock` records what is
installed. All tool config lives in `pyproject.toml`.

## 1. Commands

Always go through `uv run`. Never call `pip`, `uv pip`, `python`, `pytest`, `ruff` or `ty`
directly. To change dependencies, run `date +%F` (Hard rule 8), then `uv add <pkg>`,
`uv add --dev <pkg>` or `uv remove <pkg>`. Never edit the dependency lists by hand, and never
pin a version from memory: `uv add` picks the latest. Pin or cap a version only for a
verified compatibility reason, and say why in your report. `uv run python -c` and
`uv run python -m pydoc` are allowed for the lookups in section 5.

**Never install a package any way except `uv add`.** That bans `pip install`,
`uv pip install`, `python -m pip install`, `pipx install`, `uv tool install` and
`conda install`, whatever the reason: a missing import, a failing test or a tip from
documentation. Those commands change `.venv` without changing `pyproject.toml` and `uv.lock`,
so the code works on your machine and breaks everywhere else. If an import is missing, stop
and ask (section 3, item 7).

| Purpose | Command |
|---|---|
| Install / sync deps | `uv sync` |
| Locked versions of direct deps | `uv tree --depth 1` |
| Installed version of one package | `uv run python -c "import importlib.metadata as m; print(m.version('<pkg>'))"` |
| Check an import exists | `uv run python -c "from <pkg>.<module> import <Name>"` |
| Real signature and docstring | `uv run python -m pydoc <pkg>.<module>.<Name>` |
| Where a package's source is | `uv run python -c "import <pkg>; print(<pkg>.__file__)"` |
| Format | `uv run ruff format .` |
| Lint | `uv run ruff check .` |
| Lint, auto-fix safe issues | `uv run ruff check --fix .` |
| Type check | `uv run ty check` |
| All tests, stop at first failure | `uv run pytest --maxfail=1` |
| One feature's tests | `uv run pytest src/<package>/tests/test_<feature>.py` |
| Size of your change | `git diff --shortstat HEAD` |

**The gate** is these four, in order, all passing with zero errors and zero warnings:

```bash
uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest --maxfail=1
```

### Commands that need an API key

The OpenAI and Mistral keys are never in your shell. Never set, export or read them. Put a
wrapper in front of the `uv` command instead, and the key exists only inside that command:

| The command needs | Run it as |
|---|---|
| OpenAI | `~/.local/bin/with-openai uv run my-app ingest` |
| Mistral | `~/.local/bin/with-mistral uv run my-app ingest` |
| Both | `~/.local/bin/with-openai ~/.local/bin/with-mistral uv run my-app ingest` |

If you see `OPENAI_API_KEY is not set` or `MISTRAL_API_KEY is not set`, rerun the same
command with the missing wrapper added at the front, keeping any wrapper it already had. If
a wrapper says its key file is missing or empty, stop and tell the human. Details are in
`skills/running-uv-commands-with-api-keys/SKILL.md`.

## 2. The loop: one small feature per cycle

Finish and commit one feature before starting the next.

1. **Restate.** Write the task in one sentence and its acceptance criteria as a checklist.
   List the files you expect to touch, with a count, and estimate the changed lines. If the
   estimate is over the size limit (section 2, step 7), propose a split before you start
   (see "Sizing a cycle" below). If you cannot write clear criteria, stop and ask.
   List every third-party package the change will import, each with its locked version
   from `uv tree --depth 1` (section 5, step 1).
2. **Feature file.** Write `src/<package>/tests/features/<feature>.feature`: one `Feature`, one `Scenario`
   per acceptance criterion, each in plain `Given` / `When` / `Then` steps a non-programmer
   can read. Write no tests and no code yet.
3. **Review.** Show the human the feature file and stop. Wait for an explicit approval.
   If they ask for changes, make them and ask again.
4. **Red.** Write `src/<package>/tests/test_<feature>.py` from the approved file, with one plain pytest
   test per scenario (example below). If the function under test does not exist, add only
   its typed signature with `raise NotImplementedError` as the body. Run the tests. Every
   scenario must fail because the behavior is missing, not because of an import error or
   typo. Save the failing output.
5. **Green.** Write the smallest real change that makes one scenario pass. Repeat for each.
   Check every third-party import and call with section 5 before you write it.
6. **Gate.** Run the gate. Re-run all of it after every fix until it is fully green.
7. **Check size.** Run `git diff --shortstat HEAD`. The hard limit is **5 files** and
   **500 changed lines**, tests and feature files included. The bookkeeping files do not
   count: `docs/steps_log.md`, `docs/DECISIONS.md` and the issue tracker's export (such as
   `.beads/issues.jsonl`). Over it? Stop and propose a split. Never shrink the change to fit.
8. **Commit.** `git add` only the files you changed, then
   `git commit -m "<type>: <what changed>"` (type: `feat`, `fix`, `test`, `refactor`, `docs`).
   Never use `--no-verify`. Do not push unless told to.
9. **Report** with the template in section 8, then stop and wait.

### Sizing a cycle

Small cycles keep each commit readable on its own. These rules apply to every cycle:

1. **One module and its tests per cycle**, as the guideline. Two modules share a cycle only
   when one has no behavior to test without the other, such as an interface and its first
   implementation.
2. **Plan before code.** When a piece of work needs several cycles, write out the next few
   (typically three) as steps in `docs/steps_log.md`, each with its files and estimated size,
   and show the human before starting the first. The `steps-log-and-decisions-log` skill in
   `skills/` has the format.
3. **Split, never cram.** Clean code and good architecture come first. Never merge modules,
   drop tests, shorten names, skip error handling or otherwise distort the design to stay
   under the limit. Split at a responsibility boundary instead.
4. **Keep commits to one concern.** Planning-only changes to the logs, and release chores
   such as a README update before a push, go in their own commits.

A feature file and its tests:

```gherkin
Feature: Cart total
  Scenario: Total of several items
    Given a cart with items priced 250 and 100 cents
    When I ask for the total
    Then the total is 350 cents
```

```python
"""Tests for src/<package>/tests/features/cart_total.feature."""

from my_app.cart import cart_total


def test_total_of_several_items() -> None:
    """Scenario: Total of several items."""
    # Given a cart with items priced 250 and 100 cents
    prices = [250, 100]
    # When I ask for the total
    total = cart_total(prices)
    # Then the total is 350 cents
    assert total == 350
```

## 3. Stop and ask when

Explain in two or three sentences and wait for an answer if:

1. The request is ambiguous or has two reasonable readings.
2. A scenario cannot be built as written. Propose a change to the feature file.
3. The change goes over the size limit in section 2, step 7. Propose how to split it.
4. You would rename or remove a public function, class, module or CLI option.
5. The same gate failure survives 3 fix attempts (section 7).
6. A third-party API you need does not exist in the locked version, or section 5 does not
   settle how to call it. Say what you looked up and what you found.
7. You need a package that is not in `uv tree --depth 1`, or you would import a transitive
   dependency (Hard rule 11).

## 4. Code rules

ruff and ty enforce type hints, no `Any`, no `typing.cast`, absolute imports, and no
`print`, `TODO` or commented-out code. Fix the code they point at. These rules cover the rest:

1. **Narrow, don't silence.** Values from `json.loads`, files or untyped libraries are `Any`.
   Narrow them with `isinstance` and raise on a mismatch. This fixes ty's `unsound-return`
   and `unsound-assignment`:

   ```python
   raw = json.loads(text)
   if not isinstance(raw, dict):
       msg = f"expected a JSON object, got {type(raw).__name__}"
       raise TypeError(msg)
   ```

2. **Small functions, one job each.**
3. **No scope creep.** Do not refactor, rename or "improve" code the task does not need.
   Mention it in your report instead.
4. **Approved suppressions only.** When the human approves one, name the rule and give a
   reason: `# noqa: PLC0415 - import must follow env patching`.
5. **Layout.** Code in `src/<package>/`. Never create a top-level `tests/` folder: tests live
   inside the package, in a `tests/` folder next to the code they test (`src/<package>/tests/`
   for the package itself, `src/<package>/<module>/tests/` for a subpackage). Every `tests/`
   folder has an `__init__.py` and is excluded from the build in `pyproject.toml`. Feature files in
   `src/<package>/tests/features/<feature>.feature`. One test module per feature file:
   `src/<package>/tests/test_<feature>.py`. One test per scenario,
   named `test_<scenario_in_snake_case>`, with `Scenario: <exact name>` as its docstring and
   each `Given` / `When` / `Then` line copied as a comment above the code that does it.
6. **Mocks must match the real API.** Never use a bare `Mock()` or `MagicMock()` for a
   third-party object: it accepts any method name and any keyword, so tests pass against
   an API that does not exist. Use `create_autospec(RealClass, instance=True)` or
   `patch("<pkg>.<module>.<Name>", autospec=True)` from `unittest.mock`, so a wrong name or
   keyword fails the test. Prefer a real object or a small typed fake over any mock.
7. **Follow banned-API messages.** When ruff reports `TID251` (banned API), its message says
   what to use instead. Use that. Never import the banned name another way.
8. **Pass library options as literal keyword arguments.** ty checks every keyword you pass
   to a third-party function or options class, which is how it catches renamed parameters.
   It cannot check options passed any other way, and some libraries (docling's pipeline
   options, chromadb's `Settings`) silently drop names they do not know, so a stale option
   runs and does nothing. Write `PdfPipelineOptions(do_ocr=False, do_table_structure=True)`.
   Never build a third-party object from a dict (`Options(**cfg)`,
   `Options.model_validate({...})`), and never set its fields with `setattr` or by string
   name. If settings come from config, map each field explicitly:
   `PdfPipelineOptions(do_ocr=settings.do_ocr)`.
9. **SQLAlchemy 2.x style only.** SQLAlchemy 2 still runs most of the 1.x API without a
   warning, so these are rules, not checks:
   - Query with `select(...)` and `session.scalars(...)` or `session.execute(...)`. Never
     `session.query(...)`.
   - Models subclass `DeclarativeBase`, with `name: Mapped[str] = mapped_column(...)`.
   - Relationships use `back_populates=` on both sides. Never `backref=`. For large
     collections use `WriteOnlyMapped[...]`, never `lazy="dynamic"`.
   - In async code use `create_async_engine`, `async_sessionmaker` and `AsyncSession`, built
     once in the lifespan. Never pass `autocommit=` to a session or sessionmaker.
   - Raw SQL goes through `text("...")` with bound parameters. Never pass a plain string to
     `execute`.
10. **RAG projects: config goes through pydantic-settings.** In a RAG (retrieval-augmented
    generation) project, all settings come from one `BaseSettings` subclass in
    `src/<package>/settings.py`, built once and passed in. Use Pydantic v2 only
    (`model_validate`, `model_dump`, `ConfigDict`, `field_validator`). Never `class Config`,
    `@validator`, `.dict()` or `pydantic.v1`. Never read `os.environ` or `os.getenv` outside
    that class. Secrets are `SecretStr` and still come only through the wrappers in section 1.
    Check every name against the installed version first (section 5).

## 5. Third-party packages: check the installed version, not your memory

Do these steps for every third-party package your change imports, before you write code
that uses it. Use the exact commands. "Check the docs" from memory does not count.

1. **Find the locked version.** Run `uv tree --depth 1`. Write each package and version you
   will use into your restated task (section 2, step 1).
2. **Read the human's notes.** If `docs/library-notes.md` exists, read the part for each
   package you use. Its "use" and "never" lists override your memory.
3. **Check every name exists.** Before you write an import, run it:
   `uv run python -c "from pydantic import BaseModel, ConfigDict"`.
   If it fails, the API changed. Do not try other import paths from memory. Go to step 4.
4. **Read the real signature and docstring** of every function, method or class you call:
   `uv run python -m pydoc pydantic.BaseModel.model_dump`.
   Use only the parameter names and return type it shows.
5. **Read the source when pydoc is not enough.** Find the package folder with
   `uv run python -c "import pydantic; print(pydantic.__file__)"`, then search inside that
   folder, for example `grep -rn "def model_dump" <that folder>`. Reading `.venv` is allowed.
   Never edit anything in `.venv`.
6. **Check what changed when the version is new to you.** If the locked major version is
   not the one you know best, look for a changelog or migration guide in the package's
   folder or its `.dist-info` folder next to it, or ask the human for a link. Never use
   docs, examples or blog posts written for a different version.

**These errors mean you used an API from a different version.** They are not ordinary bugs:

- `ImportError` or `ModuleNotFoundError` for a third-party name
- `AttributeError` on a third-party object
- `TypeError: ... unexpected keyword argument` or `missing ... required argument` from a
  third-party call
- any `DeprecationWarning` (the gate turns every warning into an error)
- ty's `import-not-found`, `possibly-missing-import`, `missing-attribute`,
  `unknown-argument`, `missing-argument`, `invalid-argument-type`, `no-matching-overload`,
  `pydantic-discarded-extra-argument` or `deprecated` on a third-party name
- ruff's `TID251` (banned API): its message names the replacement

When you see one, your next action must be step 4 or step 5 for that exact name. Never
guess another spelling, import path or keyword. In your report, give the command you ran
and the line of output or source that told you the right call.

## 6. Off-limits files

Do not edit these unless the human asks for that exact change:

- `pyproject.toml` `[tool.*]` sections
- `uv.lock` and the dependency lists in `pyproject.toml` (change only through `uv add` or `uv remove`)
- CI and hook config (`.github/`, pre-commit)
- `AGENTS.md`
- `docs/library-notes.md` (suggest additions in your report's Notes line instead)
- Anything in `.venv/` (read it, never edit it)
- Any feature file the human has approved
- Any test you did not write in this cycle

## 7. When stuck

1. Read the full error output. Fix the first error first.
2. After **3 failed attempts** on the same failure, stop. Do not keep stacking changes.
3. Never `git reset --hard`, delete files or edit config to make an error go away.
4. Report the exact command, the trimmed error, what you tried and your best guess. Then wait.
5. For a third-party API error, an attempt counts only if it follows a section 5 lookup
   (step 4 or 5). Write which command you ran or which file and line you read.

## 8. Definition of done

A feature is done only when every box is true:

- [ ] Every acceptance criterion has a scenario in an approved feature file, and a test
      that failed before any code was written.
- [ ] The full gate passes with no warnings.
- [ ] No approved feature file, and no test you did not write this cycle, was changed.
- [ ] No code exists only to make a specific test pass.
- [ ] No off-limits file or suppression changed without a yes. Every dependency change was
      made with `uv add` or `uv remove`, and the report names each one and why.
- [ ] Every third-party import and call was checked against the locked version with the
      commands in section 5, and no test mocks a third-party object without `autospec`.
- [ ] Within 5 files and 500 changed lines, bookkeeping files not counted, with no design
      distorted to fit.
- [ ] One commit with a clear message and nothing unrelated in it.

Report in this shape, pasting real command output:

```text
Task: <one sentence>
Feature file: <path>, approved by the human
Red: <the failing pytest summary from before any code was written>
Done: <acceptance criteria, each checked>
Files changed: <list> (<git diff --shortstat output>)
Library APIs: <pkg>==<version> for each package used; for each new import or call, the
  command you ran and the output line that proved it (or "no third-party calls changed")
Gate: format <output> | check <output> | ty <output> | pytest <output>
Test-specific code: none, or list each branch that exists only for a test
Commit: <hash> <message>
Notes / questions: <out-of-scope things you noticed, or "none">
```

Never say done if you did not run the gate in this cycle.

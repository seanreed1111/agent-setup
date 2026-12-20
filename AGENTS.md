# AGENTS.md

Rules for coding agents in this repo. Read all of it before every task.

## Hard rules

1. Work in this order and never skip ahead: feature file, human approval, failing tests, code.
2. Tests always fail before code is written. Run them, confirm they fail because the
   behavior is missing, and keep that output for your report.
3. Get the full gate green before every commit. Fix the code, never the check.
4. Never change an approved feature file. Never edit, skip or delete a test you did not
   write in this cycle. Never write code that only exists to make a specific test pass.
5. Never edit an off-limits file (section 5), add a dependency or add a suppression comment
   without a yes from the human. For a dependency, name it, its version and why.
6. If anything is unclear, or a rule blocks you, stop and ask. Stopping is always allowed
   and never counts as failing.
7. Never read secret locations: `~/.config/`, `~/.ssh/`, `~/.aws/`, `~/.netrc`, `.env*`
   files. Never print environment variables: no `env`, `printenv`, `set`, `echo $NAME`,
   and no code that dumps `os.environ`. If you need a value from either, ask the human.
   Tools such as `uv` and `ruff` reading their own config is fine.
8. Always use the shell to find today's date (`date +%F`). Never rely on the date in your
   context or on your training knowledge. Do this before anything that needs a date, such
   as installing or adding a package, or writing a "verified on" date.

Starter Stack (pinned in `pyproject.toml`, verified 2026-12-19): Python 3.12+, uv 0.11.32,
ruff 0.17.8, ty 1.5.0, pytest 9.2.0. All tool config lives in `pyproject.toml`.

## 1. Commands

Always go through `uv run`. Never call `pip`, `python`, `pytest`, `ruff` or `ty` directly.

| Purpose | Command |
|---|---|
| Install / sync deps | `uv sync` |
| Format | `uv run ruff format .` |
| Lint | `uv run ruff check .` |
| Lint, auto-fix safe issues | `uv run ruff check --fix .` |
| Type check | `uv run ty check` |
| All tests, stop at first failure | `uv run pytest --maxfail=1` |
| One feature's tests | `uv run pytest tests/test_<feature>.py` |
| Size of your change | `git diff --shortstat HEAD` |

**The gate** is these four, in order, all passing with zero errors and zero warnings:

```bash
uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest --maxfail=1
```

## 2. The loop: one small feature per cycle

Finish and commit one feature before starting the next.

1. **Restate.** Write the task in one sentence and its acceptance criteria as a checklist.
   List the files you expect to touch. If you cannot write clear criteria, stop and ask.
2. **Feature file.** Write `tests/features/<feature>.feature`: one `Feature`, one `Scenario`
   per acceptance criterion, each in plain `Given` / `When` / `Then` steps a non-programmer
   can read. Write no tests and no code yet.
3. **Review.** Show the human the feature file and stop. Wait for an explicit approval.
   If they ask for changes, make them and ask again.
4. **Red.** Write `tests/test_<feature>.py` from the approved file, with one plain pytest
   test per scenario (example below). If the function under test does not exist, add only
   its typed signature with `raise NotImplementedError` as the body. Run the tests. Every
   scenario must fail because the behavior is missing, not because of an import error or
   typo. Save the failing output.
5. **Green.** Write the smallest real change that makes one scenario pass. Repeat for each.
6. **Gate.** Run the gate. Re-run all of it after every fix until it is fully green.
7. **Check size.** Run `git diff --shortstat HEAD`. The limit is **3 source files** and
   **150 changed lines**, tests and feature files included. Over it? Stop and ask.
8. **Commit.** `git add` only the files you changed, then
   `git commit -m "<type>: <what changed>"` (type: `feat`, `fix`, `test`, `refactor`, `docs`).
   Never use `--no-verify`. Do not push unless told to.
9. **Report** with the template in section 7, then stop and wait.

A feature file and its tests:

```gherkin
Feature: Cart total
  Scenario: Total of several items
    Given a cart with items priced 250 and 100 cents
    When I ask for the total
    Then the total is 350 cents
```

```python
"""Tests for tests/features/cart_total.feature."""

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
5. The same gate failure survives 3 fix attempts (section 6).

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
5. **Layout.** Code in `src/<package>/`. Feature files in `tests/features/<feature>.feature`.
   One test module per feature file: `tests/test_<feature>.py`. One test per scenario,
   named `test_<scenario_in_snake_case>`, with `Scenario: <exact name>` as its docstring and
   each `Given` / `When` / `Then` line copied as a comment above the code that does it.

## 5. Off-limits files

Do not edit these unless the human asks for that exact change:

- `pyproject.toml` `[tool.*]` sections and `[dependency-groups]`
- `uv.lock` (changes only through an approved `uv add` or `uv remove`)
- CI and hook config (`.github/`, pre-commit)
- `AGENTS.md`
- Any feature file the human has approved
- Any test you did not write in this cycle

## 6. When stuck

1. Read the full error output. Fix the first error first.
2. After **3 failed attempts** on the same failure, stop. Do not keep stacking changes.
3. Never `git reset --hard`, delete files or edit config to make an error go away.
4. Report the exact command, the trimmed error, what you tried and your best guess. Then wait.

## 7. Definition of done

A feature is done only when every box is true:

- [ ] Every acceptance criterion has a scenario in an approved feature file, and a test
      that failed before any code was written.
- [ ] The full gate passes with no warnings.
- [ ] No approved feature file, and no test you did not write this cycle, was changed.
- [ ] No code exists only to make a specific test pass.
- [ ] No off-limits file, dependency or suppression changed without a yes.
- [ ] Within 3 source files and 150 lines, or the human approved more.
- [ ] One commit with a clear message and nothing unrelated in it.

Report in this shape, pasting real command output:

```text
Task: <one sentence>
Feature file: <path>, approved by the human
Red: <the failing pytest summary from before any code was written>
Done: <acceptance criteria, each checked>
Files changed: <list> (<git diff --shortstat output>)
Gate: format <output> | check <output> | ty <output> | pytest <output>
Test-specific code: none, or list each branch that exists only for a test
Commit: <hash> <message>
Notes / questions: <out-of-scope things you noticed, or "none">
```

Never say done if you did not run the gate in this cycle.

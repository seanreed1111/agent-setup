---
name: writing-pytest-tests-from-gherkin-features
description: Read this when you have a feature file the human approved and must write its pytest tests, or when you review or fix such tests. It covers the test module layout, exact names and docstrings, step comments, Background fixtures, Scenario Outline parametrize, strong asserts, refusals, stubs for missing code, where fakes are allowed, and proving every test fails before the code exists. Skip it before the feature file is approved (read create-gherkin-features first), and for plain unit tests with no feature file.
---

# Writing pytest tests from Gherkin feature files

This guide tells a coding agent how to turn an approved feature file into plain pytest tests that prove the behavior, and how to show that every test fails before the code exists. It starts where `create-gherkin-features` stops, at the human's approval, and it ends when the tests fail for the right reason. After that, go back to the loop in `AGENTS.md` and write the code (the Green step).

Follow every rule. If a rule blocks you, or a rule could be read two ways, stop and ask the human.

## Contents

1. [The steps, in order](#1-the-steps-in-order)
2. [Stop and ask before writing](#2-stop-and-ask-before-writing)
3. [From feature file to test module](#3-from-feature-file-to-test-module)
4. [Names, docstrings and step comments](#4-names-docstrings-and-step-comments)
5. [The test body](#5-the-test-body)
6. [Asserts that can fail](#6-asserts-that-can-fail)
7. [Refusals](#7-refusals)
8. [Background fixtures](#8-background-fixtures)
9. [Scenario Outlines](#9-scenario-outlines)
10. [Stubs for code that doesn't exist yet](#10-stubs-for-code-that-doesnt-exist-yet)
11. [Fakes: where they are allowed](#11-fakes-where-they-are-allowed)
12. [Prove red](#12-prove-red)
13. [Worked example](#13-worked-example)
14. [Never do these](#14-never-do-these)
15. [Checklist](#15-checklist)

## 1. The steps, in order

This section is the whole procedure. Do the steps in this order and never skip ahead.

1. **Confirm approval.** The human has approved this exact feature file. If not, stop and follow `create-gherkin-features`.
2. **Read the whole feature file:** the `Background`, every `Rule`, every scenario and every `Examples` table.
3. **List every `Then`.** For each `Then` and each `And` or `But` after a `When`, write down the exact value, state or error it expects.
4. **Check the stop conditions** in section 2. If any applies, stop and ask.
5. **Write stubs** for any code the tests need that doesn't exist yet (section 10).
6. **Write the test module** with sections 3 to 9 and 11.
7. **Prove red** with section 12 and save the output.
8. **Run the checklist** in section 15.
9. **Go back to `AGENTS.md`** and continue with the Green step.

## 2. Stop and ask before writing

This section lists the problems in a feature file that you must not work around. The feature file is approved, so you may not change it yourself. If any of these is true, stop, tell the human which scenario and line, and propose a fix to the feature file:

- A `Then` has no exact, checkable outcome ("it works", "the result is correct", "some results").
- A scenario has no `When`, or more than one `When` action.
- An outline mixes rows that succeed with rows that are refused, so the test would need an `if`.
- A step needs a value the feature file doesn't give, so you would have to guess it.
- A scenario can't be built through the public API as written.

If the feature file has only happy paths and no refusals or boundary cases, don't invent extra tests. Write the tests it asks for, and mention the gap in your report.

## 3. From feature file to test module

This section maps each part of the feature file to pytest.

| In the feature file | In `src/my_app/tests/test_<feature>.py` |
|---|---|
| The file `src/my_app/tests/features/<feature>.feature` | One test module, `src/my_app/tests/test_<feature>.py`, same `<feature>` |
| `@tag` | Nothing. Add no pytest markers. |
| `Feature:` and its description | Nothing beyond the module docstring |
| `Background:` | One `@pytest.fixture` (section 8) |
| `Rule:` | Nothing. Its scenarios become tests as usual. |
| `Scenario:` | One test function |
| `Scenario Outline:` | One test function with `@pytest.mark.parametrize` (section 9) |
| `Examples:` column | One parametrize argument with the same name |
| `Examples:` row | One `pytest.param(..., id="...")` |
| Each step line | A comment above the code that does it (section 4) |

Rules for the module:

- It lives inside the package, in `src/<package>/tests/` (or the `tests/` folder of the subpackage it tests), never in a top-level `tests/`. That folder has an `__init__.py`. `testpaths = ["src"]` finds it, and `pyproject.toml` excludes `**/tests` from the wheel and sdist.
- The first line is the docstring `"""Tests for src/my_app/tests/features/<feature>.feature."""`.
- Then the imports, then the fixtures, then the tests in the same order as the scenarios in the feature file.
- The module holds exactly one test per `Scenario` or `Scenario Outline`. No more, no fewer. Plain unit tests go in a different module.
- Never share state between tests through module-level variables. Each test gets fresh objects from fixtures or builds its own.

## 4. Names, docstrings and step comments

This section makes each test traceable to its scenario, line by line.

### Test name

Build it from the exact scenario name:

1. Make the whole name lowercase.
2. Replace every run of characters that aren't `a`-`z` or `0`-`9` with one `_`.
3. Remove any `_` at the start or end.
4. Put `test_` in front.

`Withdrawal of 1 dollar over the balance is refused` becomes `test_withdrawal_of_1_dollar_over_the_balance_is_refused`.

### Docstring

The docstring is the keyword, a space, the exact scenario name copied character for character, and a period:

- `"""Scenario: Withdrawal of 1 dollar over the balance is refused."""`
- `"""Scenario Outline: Withdrawal up to the balance is paid out."""`

### Step comments

Copy every step line as a comment above the code that does it:

- The comment is `# ` then the step line exactly as written, keyword included, with the indentation removed.
- Keep `<placeholders>` as they are: `# When I withdraw <amount> dollars`.
- Copy the `Background` steps first, in every test, with ` (Background)` added at the end: `# Given an account with a balance of 100 dollars (Background)`.
- Then copy the scenario's steps in order. Every step line gets a comment, even when the code for it is in a fixture or shares a line with the next step.

Anyone should be able to put the feature file next to the test module and match them line by line.

## 5. The test body

This section fixes the shape of every test.

- **`Given` is arrange.** Build the starting state through the public API, or take it from the `Background` fixture.
- **`When` is act.** Exactly one call to the behavior under test. If it returns a value, store it: `result = cart.total()`.
- **`Then` is assert.** One `assert`, or one `pytest.raises` block, per `Then`, `And` or `But` line after the `When`.
- **No `if`, `for`, `while`, `try` or `with` other than `pytest.raises`** in a test. A test that branches or loops can pass without checking anything.
- **Reading state in a `Then` is allowed** through public attributes or query methods that change nothing, such as `account.balance` or `cart.total()`. That is not a second action.

## 6. Asserts that can fail

This section is the one weak tests get wrong most. An assert is only useful if a wrong implementation would make it fail.

| Weak (don't) | Strong (do) |
|---|---|
| `assert result` | `assert result == 70` |
| `assert result is not None` | `assert result == Order(id="a1", total=350)` |
| `assert len(items) > 0` | `assert [item.id for item in items] == ["a", "b"]` |
| `assert isinstance(total, int)` | `assert total == 350` (ty already checks the type) |
| `assert account._ledger[-1] == 30` | `assert account.balance == 70` |
| `assert order.paid` | `assert order.paid is True` |
| `with pytest.raises(Exception):` | `with pytest.raises(InsufficientFundsError, match="cannot withdraw 101 dollars"):` |

- **Exact expected values,** written as literals copied from the feature file, or the parametrize argument for an outline. Never compute the expected value, and never reuse the code's own logic to get it.
- **Observable outcomes only:** return values, public attributes, raised errors, and what a fake recorded at a boundary. Never private attributes (names starting with `_`) or the order of internal calls.
- **Whole values:** compare the whole list, object or text, not a piece of it.

## 7. Refusals

This section covers a `Then` that says an action is refused.

- Write the `When` comment and the refusal `Then` comment, then a `pytest.raises` block with only the `When` call inside it.
- Name the specific error class. Build its name from the reason in the `Then`, in CamelCase, ending in `Error`: "refused for insufficient funds" becomes `InsufficientFundsError`, "refused as an invalid amount" becomes `InvalidAmountError`. If the project already has an error class for that reason, use it.
- Add `match=` with a short, stable part of the message that you decide now, such as `"cannot withdraw 101 dollars"`. The code must produce a message that contains it. Use only letters, digits and spaces in `match=`, because it is a regular expression.
- For each `And ... is still ...` line, assert the value after the `with` block.

```python
# When I withdraw 101 dollars
# Then the withdrawal is refused for insufficient funds
with pytest.raises(InsufficientFundsError, match="cannot withdraw 101 dollars"):
    account.withdraw(101)
# And the balance is still 100 dollars
assert account.balance == 100
```

## 8. Background fixtures

This section turns a `Background` into a fixture.

- Write one `@pytest.fixture` that builds and returns the starting object, with a return type.
- Name it after the thing the `Background` creates, in snake_case: `account`, `cart`. If an `Examples` column has the same name, call the fixture `starting_<name>` instead.
- Its docstring is `Background: ` followed by the step text without its keyword, and a period: `"""Background: an account with a balance of 100 dollars."""`.
- If the `Background` creates two separate things, write one fixture for each.
- Every test in the module takes the fixture as an argument.
- With no `Background`, there is no fixture: each test does its own `Given` steps.

## 9. Scenario Outlines

This section turns a `Scenario Outline` into one parametrized test.

- Use `@pytest.mark.parametrize` with one argument per `Examples` column, named exactly like the column, in the same order. Give two or more names as a tuple of strings, such as `("amount", "balance")`, and one name as a plain string, such as `"amount"`.
- Write each row as `pytest.param(<values>, id="<id>")`, in the same order as the table.
- Convert each cell: a whole number becomes an `int` (`-5`), a number with a decimal point becomes a `float`, anything else becomes a `str` without quotes (`SAVE10` becomes `"SAVE10"`).
- Each `id` is a few lowercase words joined by `-` that say why the row is there, such as `"zero"`, `"at-the-limit"` or `"whole-balance"`. Every `id` in one test is different.
- Type every argument in the function signature: `amount: int`.
- Assert with the argument, never with a value computed from it: `assert account.balance == balance`.

## 10. Stubs for code that doesn't exist yet

This section says what you may add to `src/` before the tests run. Add only what the tests need to import and set up, so they fail on the missing behavior and nothing else.

- **Place:** the module in `src/<package>/` where the code belongs. If you can't tell which module that is, stop and ask.
- **The behavior under test** (what the `When` calls): a typed signature, a docstring, and `raise NotImplementedError` as the whole body.
- **What the `Given` steps need:** if a class the `Given` steps build doesn't exist, add it with only a constructor that stores its arguments. No checks and no logic. The fixture must work, so the tests fail in the `When`, not in setup.
- **Error classes** the `Then` lines name: add each one in full, subclassing `Exception` (or the project's existing base error), with a docstring.
- **Anything else:** nothing. No helpers and no partial logic.

```python
"""Bank accounts and withdrawals."""


class InsufficientFundsError(Exception):
    """Raised when a withdrawal is larger than the balance."""


class Account:
    """A bank account with a balance in whole dollars."""

    def __init__(self, balance: int) -> None:
        self.balance = balance

    def withdraw(self, amount: int) -> None:
        """Take amount dollars out of the account."""
        raise NotImplementedError
```

## 11. Fakes: where they are allowed

This section says what you may replace in a test.

- Never fake, mock or patch the code under test, even partly. A test that fakes the thing it tests proves nothing.
- Replace only a boundary: the network, the file system, the clock, randomness, or another service.
- Use a small hand-written fake class that matches the real one's `typing.Protocol`. Never `unittest.mock`, `MagicMock` or `monkeypatch` on the code under test.
- Assert on what the fake recorded only when a `Then` line is about that boundary, such as "Then a receipt email is sent to "ada@example.com"".
- Use pytest's `tmp_path` fixture for files. Pass fixed times and seeds in; never `sleep`.

A fake clock, for code that takes a `Clock` protocol from `src/`:

```python
from datetime import UTC, datetime


class FakeClock:
    """Stands in for the real clock: always returns the time it was given."""

    def __init__(self, now: datetime) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current
```

Inside a test, build it with a fixed time and pass it in: `clock = FakeClock(datetime(2026, 1, 2, tzinfo=UTC))`.

## 12. Prove red

This section shows that each test can catch the missing feature.

1. Run the formatter, linter and type checker. All three must pass now, even though the tests will fail:

   ```bash
   uv run ruff format . && uv run ruff check . && uv run ty check
   ```

2. Run the new test module:

   ```bash
   uv run pytest src/my_app/tests/test_<feature>.py
   ```

3. Count the results. The total must equal one per `Scenario` plus one per `Examples` row of each outline.
4. Every result must be `FAILED`, never `ERROR` or `passed`, and the reason must be the missing behavior:

   | Failure reason | What it means | What to do |
   |---|---|---|
   | `NotImplementedError` | Correct: the behavior is missing | Keep it |
   | `AssertionError` with a wrong value | Correct: the behavior is missing | Keep it |
   | `ImportError`, `ModuleNotFoundError`, `NameError` | The test or stub is broken | Fix the test or stub, run again |
   | `AttributeError`, or `TypeError` from a wrong call | The test calls the code wrongly | Fix the test or stub, run again |
   | `ERROR` at setup, "fixture not found" | The fixture is broken | Fix the fixture or stub, run again |
   | `passed` | The test checks nothing, or the behavior already exists | Make the assert stronger. If it is already exact, stop and tell the human; don't delete the test |

5. Save the `short test summary info` block and the last line for your report.

## 13. Worked example

This section turns the approved feature file from `create-gherkin-features` section 8 into stubs and tests. Everything here passes the strict ruff, ty and pytest settings from the README, with pytest 9.2.0, ruff 0.17.8 and ty 1.5.0.

`src/my_app/tests/features/account_withdrawals.feature` (approved):

```gherkin
@account
Feature: Account withdrawals
  Account holders can take money out, but never more than they have.

  Background:
    Given an account with a balance of 100 dollars

  Rule: A positive amount up to the balance is paid out

    Scenario Outline: Withdrawal up to the balance is paid out
      When I withdraw <amount> dollars
      Then the balance is <balance> dollars

      Examples:
        | amount | balance |
        | 1      | 99      |
        | 99     | 1       |
        | 100    | 0       |

  Rule: An amount over the balance is refused

    Scenario: Withdrawal of 1 dollar over the balance is refused
      When I withdraw 101 dollars
      Then the withdrawal is refused for insufficient funds
      And the balance is still 100 dollars

  Rule: An amount of zero or less is refused

    Scenario Outline: Withdrawal of zero or less is refused
      When I withdraw <amount> dollars
      Then the withdrawal is refused as an invalid amount
      And the balance is still 100 dollars

      Examples:
        | amount |
        | 0      |
        | -5     |
```

`src/my_app/account.py` (stub):

```python
"""Bank accounts and withdrawals."""


class InsufficientFundsError(Exception):
    """Raised when a withdrawal is larger than the balance."""


class InvalidAmountError(Exception):
    """Raised when a withdrawal amount is zero or negative."""


class Account:
    """A bank account with a balance in whole dollars."""

    def __init__(self, balance: int) -> None:
        self.balance = balance

    def withdraw(self, amount: int) -> None:
        """Take amount dollars out of the account."""
        raise NotImplementedError
```

`src/my_app/tests/test_account_withdrawals.py`:

```python
"""Tests for src/my_app/tests/features/account_withdrawals.feature."""

import pytest

from my_app.account import Account, InsufficientFundsError, InvalidAmountError


@pytest.fixture
def account() -> Account:
    """Background: an account with a balance of 100 dollars."""
    return Account(balance=100)


@pytest.mark.parametrize(
    ("amount", "balance"),
    [
        pytest.param(1, 99, id="smallest-amount"),
        pytest.param(99, 1, id="inside-the-balance"),
        pytest.param(100, 0, id="whole-balance"),
    ],
)
def test_withdrawal_up_to_the_balance_is_paid_out(
    account: Account, amount: int, balance: int
) -> None:
    """Scenario Outline: Withdrawal up to the balance is paid out."""
    # Given an account with a balance of 100 dollars (Background)
    # When I withdraw <amount> dollars
    account.withdraw(amount)
    # Then the balance is <balance> dollars
    assert account.balance == balance


def test_withdrawal_of_1_dollar_over_the_balance_is_refused(account: Account) -> None:
    """Scenario: Withdrawal of 1 dollar over the balance is refused."""
    # Given an account with a balance of 100 dollars (Background)
    # When I withdraw 101 dollars
    # Then the withdrawal is refused for insufficient funds
    with pytest.raises(InsufficientFundsError, match="cannot withdraw 101 dollars"):
        account.withdraw(101)
    # And the balance is still 100 dollars
    assert account.balance == 100


@pytest.mark.parametrize(
    "amount",
    [
        pytest.param(0, id="zero"),
        pytest.param(-5, id="negative"),
    ],
)
def test_withdrawal_of_zero_or_less_is_refused(account: Account, amount: int) -> None:
    """Scenario Outline: Withdrawal of zero or less is refused."""
    # Given an account with a balance of 100 dollars (Background)
    # When I withdraw <amount> dollars
    # Then the withdrawal is refused as an invalid amount
    with pytest.raises(InvalidAmountError, match="amount must be positive"):
        account.withdraw(amount)
    # And the balance is still 100 dollars
    assert account.balance == 100
```

The red run: 1 scenario plus 3 and 2 outline rows makes 6 results, all `FAILED` with `NotImplementedError`:

```text
FAILED src/my_app/tests/test_account_withdrawals.py::test_withdrawal_up_to_the_balance_is_paid_out[smallest-amount]
FAILED src/my_app/tests/test_account_withdrawals.py::test_withdrawal_up_to_the_balance_is_paid_out[inside-the-balance]
FAILED src/my_app/tests/test_account_withdrawals.py::test_withdrawal_up_to_the_balance_is_paid_out[whole-balance]
FAILED src/my_app/tests/test_account_withdrawals.py::test_withdrawal_of_1_dollar_over_the_balance_is_refused
FAILED src/my_app/tests/test_account_withdrawals.py::test_withdrawal_of_zero_or_less_is_refused[zero]
FAILED src/my_app/tests/test_account_withdrawals.py::test_withdrawal_of_zero_or_less_is_refused[negative]
============================== 6 failed in 0.03s ===============================
```

With a real `withdraw` that raises `InvalidAmountError("amount must be positive, got 0")` and `InsufficientFundsError("cannot withdraw 101 dollars from a balance of 100")`, all 6 pass.

What to notice: the fixture is the `Background`; every step is a comment; every expected value is a literal from the feature file or a parametrize argument; each refusal names its exact error and then checks the balance didn't move; the outline rows have readable ids such as `[zero]`.

## 14. Never do these

- Never write tests from a feature file the human hasn't approved, and never change an approved feature file.
- Never edit a test, its expected values or its `match=` text to make code pass. Change the code.
- Never delete or weaken an assert to get green.
- Never use `pytest.skip`, `pytest.mark.skip`, `pytest.mark.xfail` or `pytest.importorskip`.
- Never put `if`, `for`, `while` or `try` in a test.
- Never fake, mock or patch the code under test.
- Never assert on private attributes or the order of internal calls.
- Never write code that only exists to make a specific test pass, such as checking for a test's exact input.
- Never add a test the feature file doesn't ask for to this module; plain unit tests go in their own module.
- Never add pytest markers for tags, or pytest-bdd or another dependency.

## 15. Checklist

Use it before your report, and when you review someone else's tests.

- [ ] The feature file was approved, and it is unchanged.
- [ ] The module is `src/my_app/tests/test_<feature>.py` with the docstring `Tests for src/my_app/tests/features/<feature>.feature.`
- [ ] Every scenario has exactly one test, in the same order, named with the rule in section 4.
- [ ] Every docstring is the keyword and the exact scenario name, with a period.
- [ ] Every step line, `Background` steps included, is a comment above the code that does it.
- [ ] Each test has exactly one `When` call and no `if`, `for`, `while` or `try`.
- [ ] Every `Then` is an assert on an exact, observable value, or a specific error with `match=`.
- [ ] Every refusal is followed by an assert that the state did not change, when the feature file says so.
- [ ] The `Background` is a fixture; outlines use `parametrize` with column names and an `id` per row.
- [ ] Stubs hold only signatures with `raise NotImplementedError`, storing constructors and error classes.
- [ ] Nothing under test is faked; fakes only stand in for boundaries.
- [ ] ruff and ty passed, and every test was `FAILED` for the missing behavior. You saved that output.
- [ ] No skips, xfails, edited expectations or test-specific code.

---
name: writing-pytest-tests-from-gherkin-features
description: Read this when you have a feature file the human approved and must write its pytest tests, or when you review or fix such tests. It covers one test per scenario, strong asserts, Background fixtures, Scenario Outline parametrize, where fakes are allowed, and proving tests fail before code exists. Skip it before the feature file is approved (read create-gherkin-features.md first), and for plain unit tests with no feature file.
---

# Writing pytest tests from Gherkin feature files

This guide tells a coding agent how to turn an approved feature file into pytest tests that actually prove the behavior. It picks up where `create-gherkin-features.md` stops: that guide covers writing the feature file and the basic mapping, and this one covers making each test strong.

Follow every rule. If a rule blocks you, stop and ask.

## Contents

1. [Before you write a test](#1-before-you-write-a-test)
2. [One scenario, one test](#2-one-scenario-one-test)
3. [Given, When, Then as arrange, act, assert](#3-given-when-then-as-arrange-act-assert)
4. [Write asserts that can fail](#4-write-asserts-that-can-fail)
5. [Background, outlines and refusals](#5-background-outlines-and-refusals)
6. [Fakes: where they are allowed](#6-fakes-where-they-are-allowed)
7. [Prove red before green](#7-prove-red-before-green)
8. [Worked example](#8-worked-example)
9. [Never do these](#9-never-do-these)
10. [Checklist](#10-checklist)

## 1. Before you write a test

This section says what you need in hand before you start.

1. Only write tests from a feature file the human has approved.
2. Read the whole feature file, including `Background`, every `Rule` and every `Examples` table.
3. For every `Then` line, write down the exact value or error it expects. If a `Then` has no exact, checkable outcome ("it works", "the result is correct"), stop and ask the human to make it concrete in the feature file.

## 2. One scenario, one test

This section makes every test traceable to exactly one scenario.

- One test function per `Scenario` or `Scenario Outline`. No more, no fewer.
- Name it `test_<scenario_in_snake_case>`, built from the exact scenario name.
- Its docstring is `Scenario: <exact name>` or `Scenario Outline: <exact name>`, copied character for character.
- Copy every step line, `Background` steps included, as a comment above the code that does it.
- One test module per feature file: `tests/test_<feature>.py`, with the docstring `Tests for tests/features/<feature>.feature.`

Anyone should be able to put the feature file next to the test module and match them line by line.

## 3. Given, When, Then as arrange, act, assert

This section fixes the shape of every test body.

- **Given** is arrange: build the starting state through the public API or a fixture.
- **When** is act: exactly one call to the behavior under test. If a scenario seems to need two actions, it is two scenarios; stop and ask.
- **Then** is assert: one `assert` (or `pytest.raises` check) per `Then` or `And` line after the `When`.
- No `if`, `for`, `while` or `try` in a test. A test that branches can pass without checking anything.

## 4. Write asserts that can fail

This section is the one weak tests get wrong most. An assert is only useful if a wrong implementation would make it fail.

| Weak (don't) | Strong (do) |
|---|---|
| `assert result` | `assert result == 70` |
| `assert result is not None` | `assert result == Order(id="a1", total=350)` |
| `assert len(items) > 0` | `assert [item.id for item in items] == ["a", "b"]` |
| `assert isinstance(total, int)` | `assert total == 350` (ty already checks the type) |
| `assert account._ledger[-1] == 30` | `assert account.balance == 70` |
| `with pytest.raises(Exception):` | `with pytest.raises(InsufficientFundsError, match="cannot withdraw 150"):` |

- **Exact expected values,** written as literals copied from the feature file. Never compute the expected value with the same logic the code uses.
- **Observable outcomes only:** return values, public attributes, raised errors, and what a fake recorded at a boundary. Never private attributes (names starting with `_`) or the order of internal calls.
- **The specific error class** in `pytest.raises`, with `match=` on a stable part of the message. Keep only the failing call inside the `with` block.
- **State after a refusal:** when a `Then` says something did not change, assert its value after the `pytest.raises` block.

## 5. Background, outlines and refusals

This section covers the three structures beyond a plain scenario.

- **Background:** make it a `@pytest.fixture` that returns the starting object, with the docstring `Background: <step text>`. Each test takes the fixture as an argument. Never share state between tests through module-level variables.
- **Scenario Outline:** one test with `@pytest.mark.parametrize`. One parameter per `Examples` column, named after the column. Wrap each row in `pytest.param(..., id="<short-name>")` so a failure names the row.
- **Refusal and edge scenarios** (an error, a limit, an empty input): test them exactly like the happy path, one test each, with the specific error and message. If the feature file has only happy paths, don't invent edge tests in this module; mention the gap in your report.

## 6. Fakes: where they are allowed

This section says what you may replace in a test.

- Never fake, mock or patch the code under test, even partly. A test that mocks the thing it tests proves nothing.
- Only replace a boundary: the network, the file system, the clock, randomness, or another service. Use a small hand-written fake class that matches the real one's `typing.Protocol`, not `unittest.mock`.
- Assert on what the fake recorded only when the `Then` line is about that boundary ("Then a receipt email is sent").
- Use `tmp_path` for files. Pass fixed times and seeds in; never `sleep`.

## 7. Prove red before green

This section makes sure each test can catch a missing feature.

1. If the code under test doesn't exist, add only its typed signature with `raise NotImplementedError` as the body, plus any error classes the `Then` lines name.
2. Run the new test module: `uv run pytest tests/test_<feature>.py`.
3. Every test must fail, and the reason must be the missing behavior: `NotImplementedError`, or an assertion with the wrong value.
4. If a test fails with `ImportError`, `NameError`, `AttributeError`, `TypeError` from a wrong call, or "fixture not found", the test itself is broken. Fix the test and run again.
5. If a test passes before any real code exists, it checks nothing. Make the assert stronger.
6. Save the failing summary for your report.

## 8. Worked example

This section shows one feature file and the full test module written from it. The module passes the strict ruff, ty and pytest settings from the README, with pytest 9.2.0, ruff 0.17.8 and ty 1.5.0. With `withdraw` stubbed as `raise NotImplementedError`, all four tests fail; with the real code, all four pass.

`tests/features/account_withdrawals.feature`:

```gherkin
Feature: Account withdrawals
  Account holders can take money out, but never more than they have.

  Background:
    Given an account with a balance of 100 dollars

  Scenario: Withdraw less than the balance
    When I withdraw 30 dollars
    Then the balance is 70 dollars

  Scenario: Withdraw more than the balance
    When I withdraw 150 dollars
    Then the withdrawal is refused for insufficient funds
    And the balance is still 100 dollars

  Scenario Outline: Withdrawal amounts must be positive
    When I withdraw <amount> dollars
    Then the withdrawal is refused as an invalid amount

    Examples:
      | amount |
      | 0      |
      | -5     |
```

`tests/test_account_withdrawals.py`:

```python
"""Tests for tests/features/account_withdrawals.feature."""

import pytest

from my_app.account import Account, InsufficientFundsError, InvalidAmountError


@pytest.fixture
def account() -> Account:
    """Background: an account with a balance of 100 dollars."""
    return Account(balance=100)


def test_withdraw_less_than_the_balance(account: Account) -> None:
    """Scenario: Withdraw less than the balance."""
    # Given an account with a balance of 100 dollars (fixture)
    # When I withdraw 30 dollars
    account.withdraw(30)
    # Then the balance is 70 dollars
    assert account.balance == 70


def test_withdraw_more_than_the_balance(account: Account) -> None:
    """Scenario: Withdraw more than the balance."""
    # Given an account with a balance of 100 dollars (fixture)
    # When I withdraw 150 dollars
    # Then the withdrawal is refused for insufficient funds
    with pytest.raises(InsufficientFundsError, match="cannot withdraw 150"):
        account.withdraw(150)
    # And the balance is still 100 dollars
    assert account.balance == 100


@pytest.mark.parametrize(
    "amount",
    [pytest.param(0, id="zero"), pytest.param(-5, id="negative")],
)
def test_withdrawal_amounts_must_be_positive(account: Account, amount: int) -> None:
    """Scenario Outline: Withdrawal amounts must be positive."""
    # Given an account with a balance of 100 dollars (fixture)
    # When I withdraw <amount> dollars
    # Then the withdrawal is refused as an invalid amount
    with pytest.raises(InvalidAmountError, match="amount must be positive"):
        account.withdraw(amount)
```

What to notice: the fixture is the `Background`; every expected value is a literal from the feature file; the refusal tests name the exact error and then check the balance did not move; the outline rows have readable ids (`[zero]`, `[negative]`).

## 9. Never do these

- Never edit a test, its expected values or the feature file to make code pass. Change the code.
- Never use `pytest.skip`, `pytest.mark.skip`, `pytest.mark.xfail` or `pytest.importorskip`.
- Never delete or weaken an assert to get green.
- Never write code that only exists to make a specific test pass, such as checking for a test's exact input.
- Never fake the code under test.
- Never add a test the feature file doesn't ask for to this module; plain unit tests go in their own module.

## 10. Checklist

- [ ] Every scenario has exactly one test, named and docstringed from its exact name.
- [ ] Every step line is a comment above the code that does it.
- [ ] Each test has exactly one `When` action and no `if`, `for`, `while` or `try`.
- [ ] Every `Then` is an assert on an exact, observable value or a specific error with `match=`.
- [ ] `Background` is a fixture; outlines use `parametrize` with an `id` per row.
- [ ] Nothing under test is mocked; fakes only stand in for boundaries.
- [ ] Every test failed first because the behavior was missing, and you saved that output.
- [ ] No skips, xfails, edited expectations or test-specific code.
- [ ] The full gate passes.

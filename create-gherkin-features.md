---
name: create-gherkin-features
description: Read this when your task adds or changes user-visible behavior and you must write a Gherkin `.feature` file, get it approved, and turn it into plain pytest tests (uses only pytest, no pytest-bdd). Also read it when a human asks for a feature file, scenarios or acceptance criteria. Skip it for internal refactors, helpers, parsing details, bug fixes with no new behavior, or anything only a unit test would cover (section 1 decides this).
---

# Creating Gherkin feature files

This guide says how to write a Gherkin feature file that describes a feature in plain language, get it approved, and turn it into plain pytest tests. It uses only pytest: the feature file is for people to read and approve, and the tests are written from it by hand, so no pytest-bdd or other extra dependency is needed.

## Contents

1. [Feature file or plain pytest test?](#1-feature-file-or-plain-pytest-test)
2. [Where the files go](#2-where-the-files-go)
3. [The order of work](#3-the-order-of-work)
4. [Writing a feature](#4-writing-a-feature)
5. [Background, Rule and Scenario Outline](#5-background-rule-and-scenario-outline)
6. [Tags](#6-tags)
7. [Turning a feature file into pytest tests](#7-turning-a-feature-file-into-pytest-tests)
8. [Check before you hand it over](#8-check-before-you-hand-it-over)
9. [Dos and don'ts](#9-dos-and-donts)

## 1. Feature file or plain pytest test?

This section helps you decide whether something belongs in a feature file at all.

| Put it in a `.feature` file | Keep it in a plain pytest test only |
|---|---|
| Behavior a user, product owner or domain expert would recognize | Internal logic, helpers, parsing details |
| A few representative examples of a rule | Exhaustive edge cases and long input tables |
| Outcomes in domain words ("the exposure is flagged") | Exact error codes, log fields, types |
| Flows through the public API | One class or function in isolation |

If no one outside the team would ever read the scenario, it's a unit test. Don't check the same thing in both places.

Boundaries of a business rule (below, at and above a limit) go in the feature file, as `Examples` rows (section 4). Exhaustive or internal edge cases go in plain pytest.

## 2. Where the files go

This section sets the file names and paths.

- **Feature file:** `tests/features/<feature>.feature`, one `Feature` per file and one file per capability.
- **Test module:** `tests/test_<feature>.py`, exactly one per feature file, with the same `<feature>` name.
- **Grouping by area:** start the name with its area, so related features sort together: `tests/features/cart_total.feature`, `tests/features/cart_discounts.feature`.

## 3. The order of work

This section gives the steps in the order they must happen. Never skip ahead.

1. **Write the feature file.** No tests and no code yet.
2. **Get it approved.** Show the human the feature file and stop. Wait for an explicit approval. If they ask for changes, make them and ask again.
3. **Write the tests** from the approved file (section 7). Run them and confirm every one fails because the behavior is missing, not because of an import error or typo.
4. **Write the code** that makes them pass, one scenario at a time.

Once a feature file is approved, don't change it without the human's yes. If a scenario can't be built as written, stop and propose a change to the feature file.

## 4. Writing a feature

This section shows a complete feature file, then the rules it follows. The same cart example runs through the rest of this guide.

```gherkin
@cart
Feature: Cart total
  Shoppers see what they will pay before they check out.

  Background:
    Given a cart with items priced 250 and 100 cents

  Rule: The total is the sum of the item prices

    Scenario: Total of several items
      When I ask for the total
      Then the total is 350 cents

  Rule: A discount code takes a percentage off the total

    Scenario Outline: Discount codes reduce the total
      Given the discount code <code> is applied
      When I ask for the total
      Then the total is <total> cents

      Examples:
        | code   | total |
        | SAVE10 | 315   |
        | SAVE50 | 175   |
```

- **Title and why:** give the `Feature` a title and a one-line description of why it exists.
- **Declarative, not procedural:** write "When I submit the order", not "When I click the blue button and wait 2 seconds". No CSS selectors, URLs, SQL or class names.
- **One rule per scenario:** a few `Given` steps, one `When`, then `Then` steps. Use `And` or `But` for extra steps of the same kind.
- **3 to 7 steps** per scenario, counting the `Background`.
- **Domain words:** use the words the project already uses for things, not new synonyms.
- **Readable by a non-programmer:** every step should make sense to someone who has never seen the code.
- **Independent:** a scenario never depends on another scenario or on run order. Each becomes its own pytest test.

### What each keyword is for

- `Given` sets up state. It never triggers the behavior under test.
- `When` is one action.
- `Then` states an observable result. It never performs an action.

### Naming a scenario

Name the condition and the outcome: `Scenario: Discount code is rejected after it expires`. Never "Test 1" or "User tries a code". The test name and docstring come from this name.

### Bad and good

Implementation details:

```gherkin
# Bad
When the checkout endpoint receives a POST with the cart id
# Good
When I check out
```

Several behaviors in one scenario (split it into one scenario per behavior):

```gherkin
# Bad
When I add an item
And I remove an item
And I apply a code
Then everything works
```

Vague input and result:

```gherkin
# Bad
When I search for something
Then I see some results
# Good
When I search for "laptop"
Then I see a list of laptops
```

### Boundary cases

For each rule the feature touches, write one `Examples` row for every case below that applies. Use a `Scenario Outline` so this stays short.

| The rule has | Cover |
|---|---|
| A boolean flag | Both states. The `Then` also says the opposite behavior does not happen. |
| A numeric threshold | Below, at and above it |
| A range | Below the minimum, at the minimum, inside, at the maximum, above the maximum |
| A collection | Empty, one item, many items |
| A text input | Empty, whitespace only, and at and over any length limit |
| A state change | Each allowed change, plus one disallowed change that is refused |

```gherkin
Scenario Outline: Free shipping starts at 5000 cents
  Given a cart totaling <total> cents
  When I ask for the shipping cost
  Then the shipping cost is <shipping> cents

  Examples:
    | total | shipping |
    | 4999  | 500      |
    | 5000  | 0        |
    | 5001  | 0        |
```

If a rule has no boundary of these kinds, don't invent one.

## 5. Background, Rule and Scenario Outline

This section covers the three structures that keep a feature file short.

- **Background** holds only `Given` steps that every scenario in the file shares. Keep it to a line or two.
- **Rule** groups the scenarios that illustrate one business rule. Its title states the rule.
- **Scenario Outline** runs the same steps over several rows of an `Examples` table. `<name>` placeholders are filled from the table's columns. Keep the table small and meaningful, usually the boundary cases. A long table belongs in a plain parametrized pytest test instead.
- You can have several `Examples` blocks under one outline, each with its own tag, such as `@positive` and `@negative`.

## 6. Tags

This section says what tags are for here.

Tags such as `@cart` are labels for people reading the feature file. Because the tests are plain pytest, a tag doesn't become a pytest marker by itself. Don't add pytest markers to match tags unless the human asks, because registering markers means editing `pyproject.toml`, and an unregistered marker fails a strict pytest run.

## 7. Turning a feature file into pytest tests

This section maps each part of the feature file to plain pytest, then shows the tests for the cart example.

| In the feature file | In `tests/test_<feature>.py` |
|---|---|
| The `.feature` file | One test module, with a docstring naming the feature file |
| `Scenario: <name>` | One test, `test_<scenario_in_snake_case>`, with the docstring `Scenario: <exact name>` |
| `Scenario Outline: <name>` | One test with `@pytest.mark.parametrize`, one parameter per `Examples` column, with the docstring `Scenario Outline: <exact name>` |
| `Background` | A small typed helper or fixture that every test calls first |
| Each `Given` / `When` / `Then` / `And` line | Copied as a comment above the code that does it |
| `Rule:` | Nothing extra; the scenarios under it become tests as usual |

If the function under test doesn't exist yet, add only its typed signature with `raise NotImplementedError` as the body, so the tests fail for the right reason.

The tests for the cart feature above:

```python
"""Tests for tests/features/cart_total.feature."""

import pytest

from my_app.cart import Cart


def _cart_with_items() -> Cart:
    """Background: a cart with items priced 250 and 100 cents."""
    return Cart(prices=[250, 100])


def test_total_of_several_items() -> None:
    """Scenario: Total of several items."""
    # Given a cart with items priced 250 and 100 cents
    cart = _cart_with_items()
    # When I ask for the total
    total = cart.total()
    # Then the total is 350 cents
    assert total == 350


@pytest.mark.parametrize(
    ("code", "expected_total"),
    [("SAVE10", 315), ("SAVE50", 175)],
)
def test_discount_codes_reduce_the_total(code: str, expected_total: int) -> None:
    """Scenario Outline: Discount codes reduce the total."""
    # Given a cart with items priced 250 and 100 cents
    cart = _cart_with_items()
    # And the discount code <code> is applied
    cart.apply_discount(code)
    # When I ask for the total
    total = cart.total()
    # Then the total is <total> cents
    assert total == expected_total
```

This module passes the strict ruff, ty and pytest settings from the README, with pytest 9.2.0, ruff 0.17.8 and ty 1.5.0.

## 8. Check before you hand it over

This section is the checklist for the feature file and its tests.

1. Read the feature file aloud. It should make sense to someone who has never seen the code.
   - Every scenario has one `When`, a name that states condition and outcome, and no vague words such as "something", "some" or "properly".
   - Every threshold, range, flag, collection and text input the feature touches has its boundary rows (section 4).
2. Every scenario has exactly one test, named from the scenario, with the exact scenario name in its docstring.
3. Every step line appears as a comment in its test.
4. Every test failed before the code was written, for the reason you expected.
5. The full gate passes.

## 9. Dos and don'ts

- ✅ Get the feature file approved before writing any test.
- ✅ Describe what the user gets, in domain words.
- ✅ Keep one rule per scenario and 3 to 7 steps.
- ✅ Use a Scenario Outline for a few boundary cases, and plain parametrized pytest for long tables.
- ✅ Test both sides of every boundary, not only the happy path.
- ❌ Don't put two behaviors in one scenario, or make one scenario depend on another.
- ❌ Don't put UI details, URLs, SQL or class names in steps.
- ❌ Don't change an approved feature file without the human's yes.
- ❌ Don't add pytest-bdd or another dependency for this; the tests are plain pytest.
- ❌ Don't put internal edge cases in a feature file; they belong in unit tests.

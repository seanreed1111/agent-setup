---
name: create-gherkin-features
description: Read this when your task adds or changes user-visible behavior and you must write a Gherkin `.feature` file and get the human's approval for it, or when a human asks for a feature file, scenarios or acceptance criteria. It covers whether a feature file is needed, the exact file layout, how to write each scenario, boundary cases, the self-check, and how to ask for approval. It stops at approval; writing the pytest tests is in writing-pytest-tests-from-gherkin-features. Skip it for internal refactors, helpers, parsing details, bug fixes with no new behavior, or anything only a unit test would cover (section 1 decides this).
---

# Creating Gherkin feature files

This guide tells a coding agent how to write a Gherkin feature file that describes one feature in plain language, and how to get the human to approve it. It ends at approval. When the file is approved, stop using this guide and follow `writing-pytest-tests-from-gherkin-features`, which turns the file into pytest tests.

The feature file is for people to read and approve. No tool runs it: the tests are written from it by hand, in plain pytest, so no pytest-bdd or other dependency is needed.

Follow every rule. If a rule blocks you, or a rule could be read two ways, stop and ask the human.

## Contents

1. [Do you need a feature file?](#1-do-you-need-a-feature-file)
2. [The steps, in order](#2-the-steps-in-order)
3. [File name and place](#3-file-name-and-place)
4. [The file template](#4-the-file-template)
5. [Writing steps](#5-writing-steps)
6. [Naming scenarios](#6-naming-scenarios)
7. [Boundary cases](#7-boundary-cases)
8. [Worked example](#8-worked-example)
9. [Self-check](#9-self-check)
10. [Asking for approval](#10-asking-for-approval)
11. [Never do these](#11-never-do-these)

## 1. Do you need a feature file?

This section decides whether this guide applies at all.

| Write a `.feature` file for | Write only a plain pytest unit test for |
|---|---|
| Behavior a user, product owner or domain expert would recognize | Internal logic, helpers, parsing details |
| A few examples that show a business rule, with its boundaries | Exhaustive edge cases and long input tables |
| Outcomes in domain words ("the withdrawal is refused") | Exact error codes, log fields, types |
| Flows through the public API | One class or function in isolation |

Ask yourself: "Would anyone outside the team ever read this scenario?" If no, it is a unit test: stop using this guide and write the unit test in its own module. Never check the same thing in both a feature file and a unit test.

If you can't tell, stop and ask the human.

## 2. The steps, in order

This section is the whole procedure. Do the steps in this order and never skip ahead.

1. **Decide** with section 1. If you don't need a feature file, stop here.
2. **Check for an existing file.** Look in `src/<package>/tests/features/` for a file about the same capability.
   - If one exists and the human has approved it, you may not edit it on your own. Write the change you want as a short before-and-after, show it to the human and wait for a yes.
   - If none exists, go on.
3. **List the rules.** Write down each business rule the task adds or changes, one sentence each. Each acceptance criterion from the task gives at least one rule. If you can't write a rule as one clear sentence, stop and ask.
4. **List the boundaries** of each rule with the table in section 7.
5. **Write the file** with the template in section 4 and the rules in sections 5 to 7.
6. **Run the self-check** in section 9 and fix everything it finds.
7. **Ask for approval** with the message in section 10. Then stop. Write no tests and no code.
8. **Handle the reply** as section 10 says.
9. **After approval,** follow `writing-pytest-tests-from-gherkin-features`. From now on, the feature file never changes without the human's yes.

## 3. File name and place

This section sets the file name and path.

- **Path:** `src/<package>/tests/features/<feature>.feature`. Tests live inside the package, never in a top-level `tests/`. For a subpackage, use that subpackage's own `tests/` folder.
- **One capability per file,** with exactly one `Feature:` in it.
- **`<feature>`** is lowercase words joined by `_`, starting with the area so related files sort together: `account_withdrawals.feature`, `account_deposits.feature`, `cart_total.feature`.
- The tests for it will go in `src/<package>/tests/test_<feature>.py`, with the same `<feature>`. You don't write that file now; just pick a name that works for both.

## 4. The file template

This section gives the exact layout. Copy it and fill it in.

```gherkin
@<area>
Feature: <Capability in a few words>
  <One sentence: who gets what, and why it matters.>

  Background:
    Given <starting state every scenario in this file shares>

  Rule: <The business rule, as one sentence>

    Scenario: <Condition and outcome>
      Given <extra starting state, only if needed>
      When <one action>
      Then <one exact, observable result>
      And <another exact result, only if needed>

    Scenario Outline: <Condition and outcome>
      When <one action using <column_name>>
      Then <one exact result using <other_column>>

      Examples:
        | column_name | other_column |
        | value       | value        |
        | value       | value        |
```

Layout rules:

- **Indentation:** 2 spaces per level, never tabs. `Feature` at column 0; `Background` and `Rule` indented 2; `Scenario` indented 4; steps and `Examples` indented 6; table rows indented 8. Steps under `Background` are indented 4.
- **Tag:** exactly one tag, on the line above `Feature:`, naming the area: the first word of the file name (`@account` for `account_withdrawals.feature`). Tags are labels for people only. Add no other tags.
- **Description:** exactly one line under `Feature:`, saying why the feature exists.
- **Background:** use it only when every scenario in the file starts with the same `Given` steps. It holds only `Given` (and `And`) steps, one or two lines. Leave it out otherwise.
- **Rule:** put every scenario under a `Rule:`. Each `Rule:` is one business rule from step 3 of section 2. Its title states the rule as a sentence. A rule has one or more scenarios.
- **Scenario or Scenario Outline:** use a `Scenario` for one example. Use a `Scenario Outline` when two or more examples run the same steps with different values, which is usually the boundary rows from section 7.
- **Examples tables:**
  - Column names are lowercase words joined by `_`, such as `amount` or `new_balance`. Each `<column_name>` in a step must match a column, and each column must appear in a step.
  - Every row of one outline must have the same kind of outcome: all of them a value, or all of them a refusal. If some rows succeed and some are refused, split them into two outlines (the test for an outline can't branch).
  - At most 6 rows. If you need more, the extra rows are internal edge cases and belong in a unit test.
  - One `Examples:` block per outline.
- **Not allowed:** step data tables, doc strings (`"""` blocks), `*` steps, comments (`#`) and blank lines inside a scenario. Each step is one line, so it can be copied into a test as a comment.

## 5. Writing steps

This section is about the `Given`, `When` and `Then` lines themselves.

### What each keyword does

- **`Given`** sets up the starting state. It never triggers the behavior under test.
- **`When`** is exactly one action: the behavior under test. Every scenario has exactly one `When`, written in the scenario itself. The `Background` never has a `When`.
- **`Then`** states one observable result. It never performs an action.
- **`And`** and **`But`** continue the keyword before them: an `And` after a `Then` is another result.

### Rules for every step

- **Declarative, not procedural.** Say what happens, not how: "When I submit the order", not "When I click the blue button and wait 2 seconds". No CSS selectors, URLs, HTTP methods, SQL, file paths, class or function names.
- **Domain words.** Use the words the project and the task already use. Never invent a synonym. Use the same wording for the same step everywhere in the file.
- **Exact values.** Write numbers with their unit ("100 dollars", "250 cents"). Put text inputs in double quotes (`"laptop"`). Never "some", "something", "a few", "properly", "correctly" or "works".
- **3 to 7 steps per scenario,** counting the `Background` steps.
- **Readable by a non-programmer.** Every step should make sense to someone who has never seen the code.
- **Independent scenarios.** A scenario never depends on another scenario or on the order they run in.

### Every `Then` must be checkable

A test will assert each `Then` line, so each one must name an exact result. Allowed kinds:

| Kind | Example |
|---|---|
| A value | `Then the balance is 70 dollars` |
| A text | `Then the greeting is "Hello, Ada"` |
| A list, in order | `Then the results are "a", "b" and "c"` |
| A yes/no state | `Then the order is marked as paid` |
| A refusal with its reason | `Then the withdrawal is refused for insufficient funds` |
| A state that did not change | `And the balance is still 100 dollars` |
| A message sent to an outside system | `Then a receipt email is sent to "ada@example.com"` |

After every refusal, add an `And ... is still ...` line for the state the refused action would have changed.

### Bad and good

Implementation details:

```gherkin
# Bad
When the checkout endpoint receives a POST with the cart id
# Good
When I check out
```

Several behaviors in one scenario. Split it into one scenario per behavior:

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
Then the results are "Laptop 13" and "Laptop 15"
```

## 6. Naming scenarios

This section says how to name a `Scenario` or `Scenario Outline`.

- Name the condition and the outcome: `Withdrawal over the balance is refused`, `Discount code is rejected after it expires`.
- Start with a capital letter. Use only letters, digits and spaces. No punctuation, no quotes and no `<placeholders>`.
- Never "Test 1", "Happy path" or "User tries a code".
- Every scenario name in the file is different.

The test name and docstring will be built from this name, so choose it carefully.

## 7. Boundary cases

This section makes sure the feature file shows where each rule starts and stops, not only the happy path.

For each rule from step 3 of section 2, find every row below that applies, and cover each case it lists with one scenario or one `Examples` row.

| The rule has | Cover |
|---|---|
| A yes/no flag | Both states. The `Then` also says the opposite behavior does not happen. |
| A numeric limit | Below, at and above it |
| A range | Below the minimum, at the minimum, inside, at the maximum, above the maximum |
| A collection | Empty, one item, many items |
| A text input | Empty, whitespace only, and at and over any length limit |
| A state change | Each allowed change, plus one disallowed change that is refused |

A numeric limit as an outline:

```gherkin
Scenario Outline: Shipping is free from 5000 cents
  Given a cart totaling <total> cents
  When I ask for the shipping cost
  Then the shipping cost is <shipping> cents

  Examples:
    | total | shipping |
    | 4999  | 500      |
    | 5000  | 0        |
    | 5001  | 0        |
```

If a rule has none of these, don't invent a boundary. If a boundary's expected result isn't in the task, stop and ask the human what it should be; never guess an outcome.

## 8. Worked example

This section shows a complete feature file that follows every rule above. `writing-pytest-tests-from-gherkin-features` uses this same file for its worked example.

The task: "Account holders can withdraw money, but only a positive amount, and never more than their balance."

The rules from step 3 of section 2, and their boundaries from section 7:

- A positive amount up to the balance is paid out. This is a range from 1 to the balance: at the minimum (1), inside (99), at the maximum (100).
- An amount over the balance is refused: above the maximum (101).
- An amount of zero or less is refused: below the minimum (0), and a negative amount.

The paid-out rows and the refused rows have different kinds of outcome, so they are in separate scenarios.

`src/my_app/tests/features/account_withdrawals.feature`:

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

What to notice: one `When` per scenario; every `Then` is an exact value or a named refusal; each refusal is followed by a "still" line; the range is covered at both ends and past both ends; every step reads as plain English.

## 9. Self-check

This section is the checklist to run before you ask for approval. Fix every "no" first.

1. The file is at `src/<package>/tests/features/<feature>.feature` and has one tag, one `Feature:`, and a one-line description.
2. Indentation is 2 spaces per level, with no tabs.
3. Every scenario is under a `Rule:` whose title is one sentence.
4. Every scenario has exactly one `When`, and 3 to 7 steps counting the `Background`.
5. No step mentions a URL, HTTP method, SQL, file path, selector, class or function.
6. No step says "some", "something", "a few", "properly", "correctly" or "works".
7. Every `Then` and following `And` is one of the kinds in section 5, with an exact value or reason.
8. Every refusal is followed by an `And ... is still ...` line.
9. Every scenario name states condition and outcome, uses only letters, digits and spaces, and is different from the others.
10. Every `<placeholder>` matches an `Examples` column, column names are lowercase with `_`, and every row of an outline has the same kind of outcome.
11. Every limit, range, flag, collection, text input and state change has its boundary cases from section 7.
12. Read the file aloud. Someone who has never seen the code understands every line.

## 10. Asking for approval

This section says exactly how to ask and what counts as a yes.

Send the human this message, filled in, and then stop:

````text
Feature file for review: src/<package>/tests/features/<feature>.feature

```gherkin
<the whole file, exactly as saved>
```

Rules covered:
- <rule 1>
- <rule 2>

Questions: <anything you were unsure about, or "none">

Please reply "approved", or tell me what to change. I won't write tests or code until you approve.
````

What to do with the reply:

- **Approval** is a reply that clearly approves this file, such as "approved", "yes", "looks good, go ahead" or "LGTM". Go to step 9 of section 2.
- **Change requests:** make exactly the changes asked for, run the self-check in section 9 again, and send the whole message again. Don't change anything else.
- **Anything else** (a question, a comment without a decision, no reply) is not approval. Answer any question, then ask again for approval. Never start the tests on a guess.

## 11. Never do these

- Never write a test or code before the human approves the feature file.
- Never change an approved feature file without the human's yes, even to fix a typo.
- Never put two behaviors, or two `When` steps, in one scenario.
- Never make one scenario depend on another.
- Never put UI details, URLs, SQL, file paths, class or function names in steps.
- Never mix success rows and refusal rows in one outline.
- Never invent an expected outcome the task doesn't give; ask instead.
- Never put internal edge cases in a feature file; they belong in unit tests.
- Never add pytest-bdd or another dependency for feature files.

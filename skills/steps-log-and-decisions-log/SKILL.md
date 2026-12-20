---
name: steps-log-and-decisions-log
description: Read this when you start a project or a multi-step piece of work and must create or update docs/steps_log.md and docs/DECISIONS.md, record a step's status or a decision and its reason, rebuild their contents lists, or size the next steps (5 files / 500 lines). It gives the skeletons, status and prose rules, and the contents-rebuild script. Skip it for one-off edits with no steps to track.
---

# Steps log and decisions log

How to set up and keep two plain Markdown files that track a project step by step:
`docs/steps_log.md` (what is being built, in order) and `docs/DECISIONS.md` (what was decided,
and why). Both are for the human reading along as much as for the agent doing the work. Progress
and open questions should be visible at a glance, and each commit should be easy to tie back to a
step.

These files sit alongside an issue tracker (such as beads); they do not replace it. The tracker
holds the work items and their dependencies. The logs hold the reasoning in prose.

## Setup

Create both files in `docs/`, next to each other, starting from the skeletons below. Copy the TOC
script (at the end of this guide) somewhere outside the repo, or into a `scripts/` folder if the
project wants it tracked.

### `docs/steps_log.md`

````markdown
# Steps log

This log records what needs to be done, one step at a time, as the project goes along. Each step
is written as prose, not as a table. The first line under each step's heading gives its status,
which is one of `not-started`, `started` or `done`.

New steps are added at the end, numbered in order. When a step's status changes, update its
status line and, if useful, add a sentence saying what was done or what changed. The contents
list below links to every step and shows its status; it is updated whenever a step is added or
changes status.

Each step is, as a rule, one module and its tests, with its own exit check. A step's commit has a
hard limit of 5 files and 500 changed lines; the bookkeeping files do not count. Each step lists
the files it will touch and an estimate of its size before any code is written. A step that grows
past the limit is split at a responsibility boundary, never squeezed.

<!-- toc:start -->
## Contents

<!-- toc:end -->

<!--
Template for a new step:

## Step N: Short title

**Status:** not-started

What this step is for, what needs to be done, and how we will know it is finished.

Files (n): `path/one.py` and `path/tests/test_one.py`. Estimated size: about N lines.
-->

## Steps
````

### `docs/DECISIONS.md`

````markdown
# Decisions

A running log of design decisions: where the coding agent helped, where it was overridden, and
why. Each decision is marked `resolved` or `unresolved` on the first line under its heading.
Its **Resolution** section gives the outcome, or `None` while it is still open. New decisions are
added at the end, numbered in order. The contents list below links to every decision and shows
its status; it is updated whenever a decision is added or resolved.

<!-- toc:start -->
## Contents

<!-- toc:end -->

<!--
Template for a new decision:

## Decision N: Short title

**Status:** unresolved

Date, context, and the options being weighed.

**Resolution:** None
-->
````

## Rules for the steps log

1. **One heading per step:** `## Step N: Short title`, numbered in order, new steps at the end.
   Never renumber or delete a step. A step that is dropped stays, with a sentence saying why.
2. **Status first.** The first line under the heading is `**Status:** not-started`, `started`
   or `done`. Set `started` before writing any code for the step, and `done` only once its exit
   check has passed and the gate is green.
3. **Prose, never a table.** Say what the step is for, what it builds, and why it is its own
   step. A bulleted list is fine for a set of exit cases; a table is not.
4. **Plan before code.** Each step names the files it will touch, with a count, and an estimated
   size in lines. Write out the next few steps (typically three) before starting the first, so
   the order and the boundaries between steps can be checked first.
5. **An exit check.** End with how we will know the step is finished: the tests that must exist
   and pass, the command output to expect, and "the gate must pass".
6. **Update to match what was built.** When the work departs from the plan (a file moves to
   another step, a part is deferred, the design changes), rewrite the step's text to say what was
   actually built, and replace "Estimated size" with the real size. If the change is a real
   choice, record it as a decision and name the decision in the step.
7. **What's left.** When a group of steps is planned, keep a short list after the last planned
   step of the work still needed to finish that milestone.

## Rules for the decisions log

1. **One heading per decision:** `## Decision N: Short title`, numbered in order, new ones at the
   end. Never renumber or delete a decision. A reversed decision gets a new decision that names
   the old one, and the old one gets a line pointing to it.
2. **Status first:** `**Status:** unresolved` or `resolved`.
3. **Context and options.** Give the date, what prompted the decision (the step, the error, the
   request), and the options, numbered, with what each would cost. Say which one is recommended
   and why.
4. **Resolution last.** `**Resolution:** None` while open. Once settled, give the outcome, and
   whether the human chose it or the agent decided while working.
5. **Log open questions here, not only in chat.** When the agent needs the human to choose,
   it writes the question as an unresolved decision and asks for it by number. A question asked
   only in chat gets lost.
6. **What counts as a decision:** a departure from the design doc or plan, a choice between
   reasonable designs, an interpretation of an ambiguous requirement, accepting a result that
   differs from an expected one, and any rule the human sets for how work is done (such as the
   step size limits). Routine implementation detail is not a decision.

## Contents lists

Both files have a clickable `## Contents` list near the top, between `<!-- toc:start -->` and
`<!-- toc:end -->`. Each entry links to its heading with a GitHub anchor and shows the status:

```markdown
- [Step 4: Citations from stored provenance](#step-4-citations-from-stored-provenance) (done)
```

Regenerate the list every time an item is added or changes status, in the same edit, never as a
later cleanup. The script below does it and skips the templates in HTML comments:

```bash
python3 toc.py docs/steps_log.md:Step docs/DECISIONS.md:Decision
```

## Sizing steps

These limits keep each commit small enough for a person to read and understand on its own.

1. **One module and its tests per step**, as the guideline. Two modules share a step only when
   one has no behavior to test without the other (for example, an interface and its first
   implementation).
2. **Hard limit: 5 files and 500 changed lines per step commit**, tests included. Check with
   `git diff --cached --stat` before committing.
3. **Bookkeeping files do not count:** `docs/steps_log.md`, `docs/DECISIONS.md` and the issue
   tracker's export (such as `.beads/issues.jsonl`). Their changes in a step stay limited to that
   step's own entries.
4. **Estimate first.** List the files and estimate the lines before coding. If the estimate is
   over the limit, split the step before starting, at a responsibility boundary.
5. **Split, never cram.** Clean code and good architecture come first. Never merge modules,
   drop tests, shorten names, skip error handling or otherwise distort the design to stay under
   the limit. If a step grows past it while being built, stop and split it.
6. **Move shared work to where it is first needed.** If a test builder or helper planned for a
   later step is needed earlier, move it to the earlier step and update both steps' text.
7. **Separate commits for separate concerns.** Planning-only changes to the logs go in their own
   `docs:` commit. Release chores, such as updating the README before a push, go in their own
   commit too.

## Workflow for one step

1. Set the step's status to `started` and regenerate the contents list. Claim the matching
   tracker issue.
2. Build the module and its tests. Run the gate.
3. Update the step's text to match what was built, and add any decision it needed.
4. Set the status to `done`, regenerate both contents lists, close the tracker issue and export
   the tracker.
5. Check the size, then commit the code, the tests and the bookkeeping files together, with the
   step number in the message, e.g. `feat: the lookup_exposures tool (step 5, lesson 3)`.

## The TOC script

```python
"""Rebuild the clickable contents list between <!-- toc:start --> and <!-- toc:end -->.

Usage: python3 toc.py docs/steps_log.md:Step docs/DECISIONS.md:Decision
Each argument is a file and the heading word to list ("## <Word> N: Title").
"""

import re
import sys

START, END = "<!-- toc:start -->", "<!-- toc:end -->"


def anchor(title: str) -> str:
    """GitHub's heading anchor: lowercase, punctuation dropped, spaces to hyphens."""
    return re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")


def status_after(lines: list[str], index: int) -> str:
    for line in lines[index + 1 : index + 4]:
        found = re.match(r"\*\*Status:\*\* (\S+)", line)
        if found:
            return found.group(1)
    return "?"


def build(text: str, word: str) -> str:
    entries: list[str] = []
    lines = text.splitlines()
    in_comment = False
    for index, line in enumerate(lines):
        if "<!--" in line and "-->" not in line:
            in_comment = True
        if in_comment:
            in_comment = "-->" not in line
            continue
        heading = re.match(rf"## ({word} \d+: .+)$", line)
        if heading:
            title = heading.group(1)
            entries.append(f"- [{title}](#{anchor(title)}) ({status_after(lines, index)})")
    return "\n".join(["## Contents", "", *entries])


for argument in sys.argv[1:]:
    path, word = argument.split(":")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if START not in text:
        sys.exit(f"{path}: no {START} marker")
    block = f"{START}\n{build(text, word)}\n{END}"
    pattern = re.escape(START) + r".*?" + re.escape(END)
    text = re.sub(pattern, lambda _: block, text, flags=re.DOTALL)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
```

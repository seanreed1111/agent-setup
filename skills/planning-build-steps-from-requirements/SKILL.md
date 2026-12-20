---
name: planning-build-steps-from-requirements
description: Read this when a human gives you a requirements document and asks you to plan the build: you write no code and produce one Markdown execution sequence that splits the requirements into small ordered steps, each leaving the app working. It spells out every phase, gives a template and ends with a checklist. Skip it when there is no requirements document or when you are asked to implement.
---

# Prompt: design an execution sequence from a requirements document

Copy everything below the line into the coding agent. Before you send it, fill in the
three paths in **Inputs**. The prompt is written for a weak agent, so it spells out every
step, gives a template to copy, and ends with a checklist the agent must pass before it
reports back.

---

You are planning a build. You will not write any code. Your only output is one Markdown
file: an **execution sequence** that breaks a requirements document into small, ordered
steps. After each step the app must still work.

Work through the phases below in order. Do not skip a phase. If a phase tells you to stop
and ask, stop and ask.

## Inputs

- Requirements: `docs/requirements.md` (may include versioned appendices such as v1.1, v1.2)
- Repository root: the current folder
- Output file: `docs/proposed-execution-sequence.md`

## Rules

1. **Plan only.** Do not create, change or delete any file except the output file.
2. **Never read secrets.** Do not open `.env*` files (except the committed, value-free
   `.env.example`), `~/.config/`, `~/.ssh/`, `~/.aws/` or `~/.netrc`, and do not print
   environment variables.
3. **Don't invent.** Every requirement ID, file name, function name, command and
   acceptance criterion you mention must come from a file you read. If a name you need
   isn't defined anywhere, describe the thing in words and add an open question.
   Don't make up a name.
4. **Plain English.** Short sentences, common words, active voice. No marketing words
   ("robust", "seamless", "leverage"). Use backticks for code, commands, file names
   and settings.
5. **If two files disagree, don't pick one.** Record the conflict as an open question
   (Phase 5) and plan around it.

## Phase 1: Read everything first

Read these files in full before you write anything. Make a list of what you read.

1. The requirements document, including every appendix.
2. `AGENTS.md`, `CLAUDE.md`, `CRITERIA.md`, `README.md` and `CONTRIBUTING.md` at the
   repository root, if they exist. Read every one that exists.
3. `pyproject.toml` (or the project's equivalent): note the package name, the console
   script entry points, the test paths, and the lint and type-check tools.
4. Every file under `src/` (or the project's code folder) and its tests. Note which
   modules exist and which are only named somewhere but don't exist yet.
5. Any `docs/` files that describe design, criteria or decisions.

Then write down, in scratch notes that won't go in the output:

- **Requirement IDs.** Every ID in the requirements (for example `IX-1`, `QA-3`, `EC-12`,
  `NF-4`), with a three-to-eight-word summary of each. Include the IDs from every appendix.
- **Acceptance criteria.** Every numbered acceptance criterion, for each version.
- **Starting point.** What already exists and works, what is referenced but missing (for
  example, an entry point that names a module that isn't there), and what is broken.
- **Named design.** File names, class names, function signatures and exact output strings
  that the criteria or design docs already fix. You must use these names exactly.
- **Rules for each cycle.** Limits on step size (files, lines), required test layout,
  required order of work (for example, feature file before tests), and the gate commands.

To check you found every ID, search the requirements file for the ID pattern, for example:

```bash
grep -oE '\b[A-Z]{2}-[0-9]+\b' docs/requirements.md | sort -u
```

Compare the result with your list. They must match.

## Phase 2: Decide the order

Put the work in an order that follows these principles. They are listed most important first.

1. **Step 0 is a walking skeleton.** The smallest change that makes the app's main command
   run end to end: it installs, it starts, and it prints something correct (for example the
   usage message). If the entry point is broken today, step 0 fixes it.
2. **Every step ends with a working app.** No command is ever half-built. If a feature is
   too big for one step, split it into a **library-only** step (code and tests, nothing in
   the CLI changes) and a **wiring** step that connects it to the CLI.
3. **Show the user what it does, and why, as early as possible.** For a retrieval or RAG
   app, citations, sources and visible search results come in the first end-to-end
   slice, before anything that changes how retrieval works (keyword search, hybrid
   search, reranking, filters). For other apps, the equivalent is whatever lets a person
   check that the output is correct.
4. **Follow the data.** Load, then store, then query, then present, then extras.
5. **Keep the current default until the new one is ready.** When a version adds a new
   default (for example a new search mode or reranking turned on), first add it as an
   option. Make it the default only in a later step, after it works and is tested.
6. **Put things that need a human decision late, and wall them off.** A new dependency, a
   model choice or a license question goes in its own step. Earlier steps use a fake or a
   protocol so they don't depend on the decision. Mark that step **stop and ask before
   choosing**.
7. **Tests run offline from the start.** Use fake embeddings, scripted models, generated
   input files in a temporary folder, and fake credentials. Any test that needs the real
   service is skipped unless the person running it turns it on.
8. **End every version with a sign-off step.** It reruns that version's acceptance
   criteria, plus the earlier versions' criteria in the new default configuration, times
   anything the non-functional requirements measure, records licenses, and updates the
   user guide.
9. **Small steps.** Aim for one module or one CLI behavior per step. If the repo has a size
   limit for each cycle, check each step against it. If a step is bigger, split it or list
   it as an open question.

Number the steps from 0. Group them under one heading per version (`v1`, `v1.1`, ...).

## Phase 3: Check coverage before you write

Make a table in your scratch notes: one row per requirement ID, with the step that
delivers it. Then check:

- Every requirement ID has at least one step. A requirement that is a rule for every mode
  (for example "every v1 requirement holds in every mode") goes in the sign-off step.
- Every acceptance criterion is run by hand in some step's **Check** or in a sign-off step.
- Every edge case has a test in the step that delivers it.
- No step uses something that a later step builds.

Fix the order until all four checks pass.

## Phase 4: Write the file

Write `docs/proposed-execution-sequence.md` with exactly these sections, in this order.

### 1. Title and table of contents

```markdown
# Proposed execution sequence

## Contents

- [What "working app" means here](#what-working-app-means-here)
- [Starting point](#starting-point)
- [Overview](#overview)
- [v1](#v1)
  - [Step 0: Walking skeleton](#step-0-walking-skeleton)
  - ...
- [Open questions and conflicts to settle before or during the build](#open-questions-and-conflicts-to-settle-before-or-during-the-build)
```

Link every `##` heading and every step heading, with steps nested under their version.
Make each anchor the way GitHub does: lowercase the heading, delete backticks and every
punctuation mark except hyphens, and turn each space into a hyphen. Examples:

- `### Step 2: \`app ingest\`` becomes `#step-2-app-ingest`
- `## v1.1: keyword search` becomes `#v11-keyword-search`
- `### Step 9: Scanned PDFs (EC-4)` becomes `#step-9-scanned-pdfs-ec-4`

### 2. Introduction (one paragraph, no heading)

Say which requirements document and versions the plan covers, which existing design or
criteria files it follows, and what it adds that those files don't cover yet.

### 3. `## What "working app" means here`

A bullet list of what is true after **every** step:

- The exact gate commands, taken from the repo's rules (for example sync, tests, lint and
  type check), all passing. Say that tests run offline, and how (fakes, scripted models,
  generated files).
- The main command runs and does everything earlier steps added.
- The build produces packages with no tests in them, if the requirements or rules ask for that.
- Each step has a **Check** you can run by hand. Say which credentials those checks need,
  and from which step.

Then one sentence about library-only steps: they leave the app working, and the next step
wires them in.

### 4. `## Starting point`

What is already in the repo, by file and class name. Point out in **bold** anything
referenced but missing, and say which step fixes it.

### 5. `## Overview`

A table with one row per step:

```markdown
| Step | Delivers | Main IDs |
| --- | --- | --- |
| 0 | `app` runs and prints usage | EC-12, NF-3 |
```

"Delivers" is what a user or developer can do after the step, in under 12 words. "Main IDs"
lists the requirement IDs, shortened where they run in order (`QA-1/2/4`, `HY-1–5`). Escape
a `|` inside a cell as `\|`.

Put a `---` line after the table and between versions.

### 6. One `## <version>` section per version, with one `### Step N: <name>` per step

Use this template for every step except sign-off steps:

```markdown
### Step N: <short name>

- **Build:** <what to add or change, naming modules, classes, functions, settings, flags and
  exact output strings. Cite the design section, for example (CRITERIA 1.4 to 1.7), and the
  requirement IDs in brackets after the sentence they belong to (IX-2).>
- **Tests:** <the behaviors the offline tests prove, each with its requirement or edge-case
  ID. Name the fake or generated input they use.>
- **Check:** <one command a person runs by hand, and what they should see. Name the
  acceptance criterion it proves, for example (acceptance 2) or (§A.7 criterion 1).>
```

When **Build** has more than two parts, make it a nested list with one bullet per module.

For a library-only step, the **Check** is: "the CLI is unchanged and still works."

For a step that waits on a human decision, end **Build** with "**stop and ask before
choosing**" and point to the open question.

Sign-off steps have one bullet: which acceptance criteria to rerun and in which
configuration, what to time or record, and which guide to update.

Here is a correctly written step, as an example of the level of detail:

```markdown
### Step 2: `app ingest`

- **Build:** `split_pages`, chunk IDs `"<file>:p<page>:c<n>"`, `make_embeddings`,
  `open_vector_store` and `build_index`, which builds everything before it replaces the old
  index folder (CRITERIA 1.4 to 1.7). Wire up `ingest` to print `Indexed <n> chunks into
  <index_dir>`, or `Index not rebuilt: <error>`.
- **Tests:** IDs are stable across two builds (SC-2, acceptance 12). An empty folder gives 0
  (EC-1). Deleting a PDF and rebuilding removes its chunks (IX-2). A failed build leaves the
  old index in place. Tests use a fake embedding.
- **Check:** `uv run app ingest` prints the chunk count and the index folder (acceptance 1).
```

### 7. `## Open questions and conflicts to settle before or during the build`

A numbered list. Each item starts with a **bold short title**, then explains in two or
three sentences. Include:

- Every conflict between files you read: for example the repo's rules against the global
  rules, against `pyproject.toml`, or against the design criteria (test layout, size limits
  per cycle, required order of work, "no new dependencies").
- Every decision the plan puts off (new dependencies, model choice, licensing), with the
  step where it must be made.
- Every unknown that a step depends on (for example "check what OCR support the loader
  offers before step 9"), with that step's number.
- Anything the requirements allow that the current code or README contradicts.

If an item has already been settled, keep it, add **resolved <date>** to its title, and say
what was decided.

## Phase 5: Check your work

Go through every item. If one fails, fix the file and run through the whole list again.

- [ ] Every requirement ID from Phase 1 appears in the file at least once. Check by running
      the same `grep` on the output file and comparing the two lists.
- [ ] Every acceptance criterion, for every version, is named in a **Check** or a sign-off step.
- [ ] Step 0 makes the main command run. No step leaves a command half-built.
- [ ] Citations or visible results come before any step that changes retrieval (RAG apps).
- [ ] No step uses something a later step builds.
- [ ] Every step except sign-offs has **Build**, **Tests** and **Check**.
- [ ] Every name in backticks exists in a file you read, or is defined by the step that
      builds it. Nothing is made up.
- [ ] The Overview table has one row per step, and its step names match the headings.
- [ ] Every table of contents link matches its heading's anchor.
- [ ] Each new dependency or open decision has its own step, marked **stop and ask**.
- [ ] Every conflict between files you read is in the open questions.
- [ ] You changed no file other than the output file.

## Report

When every box is checked, reply with:

1. The output file's path.
2. The number of steps and versions.
3. Any requirement IDs you could not place, and why. Write "none" if every ID has a step.
4. The open questions that block step 0 or step 1, if there are any.

Then stop. Do not start building.

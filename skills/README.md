# Skills

Task guides for coding agents, in the open Agent Skills layout: one folder per skill, each with a `SKILL.md` that starts with YAML frontmatter.

```
skills/<name>/SKILL.md      required; <name> equals the folder name
skills/<name>/<other files> optional files the skill bundles (scripts, templates)
```

## How an agent uses a skill

Frontmatter has two required fields:

- `name`: the skill's id; it must equal its folder name.
- `description`: when to read the skill ("Read this when ..."), and when to skip it.

An agent should read only the `name` and `description` of every skill up front, and open a full `SKILL.md` only when the current task matches its description. Agents with native skill support (Claude Code, Codex, Gemini CLI, Copilot and others) do this on their own. For an agent without it, `AGENTS.md` tells it to scan `skills/*/SKILL.md` frontmatter first (`head -5 skills/*/SKILL.md`).

Claude Code looks in `.claude/skills/`. To use these there, symlink: `ln -s ../skills .claude/skills` (or copy the folders).

## Index

| Skill | Read it when |
|---|---|
| `create-gherkin-features` | Your task adds or changes user-visible behavior: write a feature file and get approval. |
| `writing-pytest-tests-from-gherkin-features` | A feature file is approved: turn it into pytest tests that fail first. |
| `building-async-fastapi-backends` | You build or change a FastAPI backend. |
| `python-exception-handling-best-practices` | You raise, catch, wrap, log or test errors. |
| `writing-docker-compose-files-with-protected-secrets` | You write a Dockerfile or compose file, or pass secrets to containers. |
| `running-commands-with-the-openai-api-key` | A command needs the OpenAI key (bundles `settings.py`). |
| `running-commands-with-the-mistral-api-key` | A command needs the Mistral key (bundles `settings.py`). |
| `running-uv-commands-with-api-keys` | You run a uv command that needs the OpenAI key, the Mistral key or both (which prefix to use). |
| `checking-installed-package-apis` | You are about to import or call a third-party package: look up what the installed `.venv` version offers. |
| `gitleaks-install-instructions` | You set up secret scanning, or need a fake key in a test. |
| `steps-log-and-decisions-log` | You start multi-step work and must track steps and decisions. |
| `planning-build-steps-from-requirements` | A human hands you a requirements document to plan. |
| `docling-ingestion-steps` | You build the rag-101 PDF ingestion stage. |
| `uv-project-setup` | You create a Python project, or change dependencies, packaging or tool config (the owner's uv rules). |

## Adding a skill

Make `skills/<name>/SKILL.md` with `name` (equal to the folder) and a `description` that says when to read it and when to skip it. Add a row to the index above.

---
name: checking-installed-package-apis
description: Read this before you write any import of, or call to, a third-party package (anything that is not the standard library). It shows how to look up what the version installed in this repo's .venv really offers, one command per question. Skip it only when your change uses the standard library alone.
---

# Checking installed package APIs

The packages installed in this repo's `.venv` are the only APIs you may use (Hard rule 11 in
`AGENTS.md`). Your memory, web docs, blog posts and doc tools are not sources. The installed code is.

## What you may import

1. The standard library.
2. A package listed by `uv tree --depth 1` (a direct dependency).

Never import a transitive dependency (a package that only appears deeper in `uv tree`), and never
import a package that is not installed. If you need one, stop and ask the human. Never `pip install`
it.

## Lookups: one command per question

Replace `X` with the package and `Y` with the name. Run them from the repo root.

| Question | Command |
|---|---|
| Which packages and versions may I use? | `uv tree --depth 1` |
| Is the package installed? | `uv run python -c "import X"` |
| What names does it export? | `uv run python -c "import X; print([n for n in dir(X) if not n.startswith('_')])"` |
| Does this import exist? | `uv run python -c "from X.mod import Y"` |
| What is the exact signature? | `uv run python -c "import inspect; from X.mod import Y; print(inspect.signature(Y))"` |
| What does it do, and what are its parameters? | `uv run python -m pydoc X.mod.Y` |
| Where is the source? | `uv run python -c "import X; print(X.__file__)"`, then `grep -rn "def Y" <that folder>` |
| Is there a migration guide? | look in `<that folder>` and the `X-<version>.dist-info` folder next to it |

Reading `.venv` is allowed. Never edit anything in it.

## Rules

1. Look up every name you will use before you write it: the import, then each function, method,
   class and keyword argument.
2. Use only the parameter names and return types the lookup shows.
3. If a lookup fails, the API does not exist for you. Do not try another spelling or import path
   from memory. Stop and ask (`AGENTS.md` section 3).
4. Never use web search, web docs, MCP doc tools or examples for this. They may describe a
   different version.
5. In your report, give the command you ran and the output line that proved each import and call.
   "Checked" with no output does not count.

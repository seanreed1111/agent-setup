---
name: writing-docker-compose-files-with-protected-secrets
description: Read this when you write or change a compose.yaml, Dockerfile, .dockerignore or .env.example, add a service such as Postgres or Redis, pass passwords or keys to containers, set healthchecks or ports, or connect containers to each other. It covers pinned images, secrets as files under /run/secrets, hardening, and the app code the stack expects. Skip it for app code with no container change (see building-async-fastapi-backends.md).
---

# Writing Docker Compose files with protected secrets

This guide tells a coding agent how to write simple, modern Docker Compose files that keep passwords and keys out of the image, the environment and git. It builds one stack up in three stages, from the FastAPI app in `building-async-fastapi-backends.md` alone to five containers: two built from local code and three pulled from registries. Every `compose.yaml` here passes `docker compose config`.

Follow every rule. If a rule blocks you, stop and ask.

## Contents

1. [Versions](#1-versions)
2. [Ground rules](#2-ground-rules)
3. [Files in the project](#3-files-in-the-project)
4. [How secrets work](#4-how-secrets-work)
5. [The Dockerfile for local code](#5-the-dockerfile-for-local-code)
6. [Stage 1: the app alone](#6-stage-1-the-app-alone)
7. [Stage 2: app and Postgres](#7-stage-2-app-and-postgres)
8. [Stage 3: the full five-container stack](#8-stage-3-the-full-five-container-stack)
9. [Networking between containers](#9-networking-between-containers)
10. [App code the stack expects](#10-app-code-the-stack-expects)
11. [Run and check](#11-run-and-check)
12. [WSL notes](#12-wsl-notes)
13. [Dos and don'ts](#13-dos-and-donts)
14. [Checklist](#14-checklist)

## 1. Versions

This section pins everything. These were the latest releases on 2026-12-19.

| Thing | Version | Where it comes from |
|---|---|---|
| Docker Compose | v5.8.1 | the `docker compose` plugin |
| Docker Engine | 29.10.2 | Docker Desktop or docker-ce |
| `python` image | `3.12.16-slim-trixie` | Docker Hub, base for local code |
| `ghcr.io/astral-sh/uv` image | `0.11.32` | GitHub Container Registry, supplies uv at build time |
| `postgres` image | `18.7-trixie` | Docker Hub |
| `redis` image | `8.12.2-trixie` | Docker Hub |
| `adminer` image | `6.3.2` | Docker Hub, dev-only database browser |

Postgres 19.0 is out; this guide stays on 18.7, the newest release of the previous major, until 19 has had its first fixes. To pin even harder, add the digest after the tag (`postgres:18.7-trixie@sha256:...`); `docker buildx imagetools inspect postgres:18.7-trixie` prints it.

## 2. Ground rules

This section covers the basics every file must follow.

- Name the file `compose.yaml`. Start it with `name: <project>`. Don't write a `version:` key; it's obsolete.
- Run `docker compose` (with a space). Never `docker-compose`, the retired v1 tool.
- Pin every pulled image to an exact tag. Never `latest` or a bare major like `postgres:18`.
- One concern per service: the app, the worker, the database, the cache. Never two processes in one container.
- Use the default network, and reach other services by service name (section 9). Never switch to the two-network layout without asking the human first.
- Publish only what you open in a browser, and only on `127.0.0.1`. Databases and caches publish no ports.
- Every service gets a `healthcheck`, and every `depends_on` uses `condition: service_healthy`.
- Every service gets `security_opt: [no-new-privileges:true]` and a memory and CPU limit under `deploy.resources.limits`.
- Your own containers also get a non-root `user`, `read_only: true` and `cap_drop: [ALL]`, with a `tmpfs` for any folder they must write to. Pulled database images manage their own users; don't add those three there.
- Keep data in named volumes. Don't bind-mount source code into these services.

## 3. Files in the project

This section lists what goes in the repo and what must never be committed.

```text
compose.yaml        # committed
Dockerfile          # committed
.dockerignore       # committed: keeps .env, secrets/ and .git out of images
.env.example        # committed: every non-secret setting, with safe values
.env                # NOT committed: your local copy of .env.example
secrets/            # NOT committed: one file per secret
  db_password.txt
  redis_password.txt
  redis_users.acl
```

Add these lines to `.gitignore`:

```gitignore
.env
secrets/
```

`.dockerignore`:

```text
.env
secrets/
.git/
.venv/
**/__pycache__/
.pytest_cache/
.ruff_cache/
tests/
```

`.env.example`:

```bash
# Copy to .env and edit. Non-secret settings only: passwords go in secrets/.
POSTGRES_DB=todo
POSTGRES_USER=todo
APP_PORT=8000
APP_SHOWS_API_DOCS=false
```

`.env` is only for settings that are safe to read, like names and ports. Compose fills `${POSTGRES_DB}` from it. `${VAR:?message}` stops with that message when a required setting is missing; `${VAR:-default}` falls back to a default.

## 4. How secrets work

This section is the core of the guide. A secret is a file on the host that Compose mounts read-only inside the container at `/run/secrets/<name>`.

1. Declare each secret once in the top-level `secrets:` block, pointing at a file in `secrets/`.
2. List it under each service that needs it. Services that don't list it can't see it.
3. Pass the app the path, never the value: `APP_DATABASE_PASSWORD_FILE: /run/secrets/db_password`. The app reads the file (section 10). Official images do the same with their `*_FILE` variables, such as `POSTGRES_PASSWORD_FILE`.
4. For a pulled image with no `*_FILE` variable, mount a config file as a secret instead. Redis reads its password from an ACL file (`--aclfile`), so the password never appears in the command line or `ps`.

Create the secrets once, from the project root:

```bash
mkdir -p secrets && chmod 700 secrets
openssl rand -base64 32 | tr -d '\n' > secrets/db_password.txt
openssl rand -base64 32 | tr -d '\n' > secrets/redis_password.txt
printf 'user default on >%s ~* &* +@all\n' "$(cat secrets/redis_password.txt)" > secrets/redis_users.acl
chmod 644 secrets/*
```

The folder is `700` so only you can open it on the host. The files are `644` because the containers run as their own users and read them through the mount.

For tests and CI, use fake values that contain `FAKEFAKEFAKE`, such as `printf 'FAKEFAKEFAKE-ci-db-password' > secrets/db_password.txt`, so gitleaks lets them through (see `gitleaks-install-instructions.md`).

Never put a secret value:

- in `environment:` or `.env` (anyone who runs `docker inspect` or `docker compose config` sees it),
- in a build `args:` or `ENV` line (it's baked into the image layers),
- in `command:` (it shows in `ps` and `docker inspect`),
- in a log line or an error message.

## 5. The Dockerfile for local code

This section builds both of your own containers from one Dockerfile with two targets: `api` runs the FastAPI app, `worker` runs a background job loop. Same code and dependencies, different command.

```dockerfile
# syntax=docker/dockerfile:1

# Stage "uv": only supplies the pinned uv binary.
FROM ghcr.io/astral-sh/uv:0.11.32 AS uv

# Stage "base": Python, dependencies and the app code, run as a non-root user.
FROM python:3.12.16-slim-trixie AS base
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
# Dependencies first, so this layer is cached until uv.lock changes.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev
RUN useradd --system --uid 10001 --no-create-home app
USER 10001
ENV PATH="/app/.venv/bin:$PATH"

# Target "api": the FastAPI app.
FROM base AS api
EXPOSE 8000
CMD ["uvicorn", "todo_api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

# Target "worker": the background worker, same code, different command.
FROM base AS worker
CMD ["python", "-m", "todo_api.worker"]
```

It copies `uv.lock` before the code so the dependency layer is cached, installs without dev tools, and runs as user `10001`. Nothing secret is copied in, and `.dockerignore` keeps `.env` and `secrets/` out of the build context.

## 6. Stage 1: the app alone

This section starts with the smallest working stack: one container built from local code.

```mermaid
flowchart LR
  you[Your browser] -->|127.0.0.1:8000| api[api<br/>built locally, target api]
```

```yaml
name: todo-api

services:
  api:
    build:
      context: .
      target: api
    environment:
      APP_SHOWS_API_DOCS: ${APP_SHOWS_API_DOCS:-false}
    ports:
      - "127.0.0.1:${APP_PORT:-8000}:8000"
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)
      interval: 10s
      timeout: 3s
      retries: 5
      start_period: 10s
    user: "10001:10001"
    read_only: true
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "1.0"
          memory: 512M
    restart: unless-stopped
```

`read_only: true` works here because the app writes nothing to disk.

## 7. Stage 2: app and Postgres

This section adds a pulled database and the first secret. The app now waits for Postgres to be healthy, and both read the same password file.

```mermaid
flowchart LR
  you[Your browser] -->|127.0.0.1:8000| api[api<br/>built locally]
  api -->|waits for healthy| db[(db<br/>postgres:18.7-trixie)]
  secret[/secrets/db_password.txt/] -.->|/run/secrets/db_password| api
  secret -.->|/run/secrets/db_password| db
```

```yaml
name: todo-api

services:
  api:
    build:
      context: .
      target: api
    environment:
      APP_SHOWS_API_DOCS: ${APP_SHOWS_API_DOCS:-false}
      APP_DATABASE_HOST: db
      APP_DATABASE_NAME: ${POSTGRES_DB:?set POSTGRES_DB in .env}
      APP_DATABASE_USER: ${POSTGRES_USER:?set POSTGRES_USER in .env}
      APP_DATABASE_PASSWORD_FILE: /run/secrets/db_password
    secrets:
      - db_password
    ports:
      - "127.0.0.1:${APP_PORT:-8000}:8000"
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)
      interval: 10s
      timeout: 3s
      retries: 5
      start_period: 10s
    user: "10001:10001"
    read_only: true
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "1.0"
          memory: 512M
    restart: unless-stopped

  db:
    image: postgres:18.7-trixie
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?set POSTGRES_DB in .env}
      POSTGRES_USER: ${POSTGRES_USER:?set POSTGRES_USER in .env}
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets:
      - db_password
    volumes:
      - db-data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U \"$${POSTGRES_USER}\" -d \"$${POSTGRES_DB}\""]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 10s
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "1.0"
          memory: 1G
    restart: unless-stopped

secrets:
  db_password:
    file: ./secrets/db_password.txt

volumes:
  db-data:
```

What changed: the `db` service, the `db_password` secret, the `db-data` volume, and `depends_on` with `service_healthy`. Postgres 18 images keep their data under `/var/lib/postgresql`, so mount the volume there. `$$` in a healthcheck passes a literal `$` to the container's shell, so it reads the container's variables, not your `.env`.

## 8. Stage 3: the full five-container stack

This section grows the stack to five containers with mixed sources:

| Service | Source | Job |
|---|---|---|
| `api` | built locally, target `api` | the FastAPI app |
| `worker` | built locally, target `worker` | background jobs |
| `db` | pulled, `postgres:18.7-trixie` | database |
| `redis` | pulled, `redis:8.12.2-trixie` | cache and job queue |
| `adminer` | pulled, `adminer:6.3.2`, `dev` profile only | browse the database while developing |

```mermaid
flowchart LR
  you[Your browser] -->|127.0.0.1:8000| api[api<br/>built locally]
  you -->|127.0.0.1:8080, dev profile| adminer[adminer<br/>pulled]
  api --> db[(db<br/>postgres)]
  api --> redis[(redis)]
  worker[worker<br/>built locally] --> db
  worker --> redis
  adminer --> db
```

```yaml
name: todo-api

services:
  api:
    build:
      context: .
      target: api
    environment:
      APP_SHOWS_API_DOCS: ${APP_SHOWS_API_DOCS:-false}
      APP_DATABASE_HOST: db
      APP_DATABASE_NAME: ${POSTGRES_DB:?set POSTGRES_DB in .env}
      APP_DATABASE_USER: ${POSTGRES_USER:?set POSTGRES_USER in .env}
      APP_DATABASE_PASSWORD_FILE: /run/secrets/db_password
      APP_REDIS_HOST: redis
      APP_REDIS_PASSWORD_FILE: /run/secrets/redis_password
    secrets:
      - db_password
      - redis_password
    ports:
      - "127.0.0.1:${APP_PORT:-8000}:8000"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)
      interval: 10s
      timeout: 3s
      retries: 5
      start_period: 10s
    user: "10001:10001"
    read_only: true
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "1.0"
          memory: 512M
    restart: unless-stopped

  worker:
    build:
      context: .
      target: worker
    environment:
      APP_DATABASE_HOST: db
      APP_DATABASE_NAME: ${POSTGRES_DB:?set POSTGRES_DB in .env}
      APP_DATABASE_USER: ${POSTGRES_USER:?set POSTGRES_USER in .env}
      APP_DATABASE_PASSWORD_FILE: /run/secrets/db_password
      APP_REDIS_HOST: redis
      APP_REDIS_PASSWORD_FILE: /run/secrets/redis_password
    secrets:
      - db_password
      - redis_password
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "test $$(( $$(date +%s) - $$(stat -c %Y /run/worker/heartbeat) )) -lt 30"]
      interval: 15s
      timeout: 3s
      retries: 3
      start_period: 15s
    user: "10001:10001"
    read_only: true
    tmpfs:
      - /run/worker
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "0.5"
          memory: 256M
    restart: unless-stopped

  db:
    image: postgres:18.7-trixie
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?set POSTGRES_DB in .env}
      POSTGRES_USER: ${POSTGRES_USER:?set POSTGRES_USER in .env}
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets:
      - db_password
    volumes:
      - db-data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U \"$${POSTGRES_USER}\" -d \"$${POSTGRES_DB}\""]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 10s
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "1.0"
          memory: 1G
    restart: unless-stopped

  redis:
    image: redis:8.12.2-trixie
    command: ["redis-server", "--aclfile", "/run/secrets/redis_users_acl", "--appendonly", "yes"]
    secrets:
      - redis_users_acl
      - redis_password
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD-SHELL", "REDISCLI_AUTH=\"$$(cat /run/secrets/redis_password)\" redis-cli ping | grep -q PONG"]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 5s
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "0.5"
          memory: 256M
    restart: unless-stopped

  adminer:
    image: adminer:6.3.2
    profiles:
      - dev
    ports:
      - "127.0.0.1:8080:8080"
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "php", "-r", "exit(@fsockopen('127.0.0.1', 8080) ? 0 : 1);"]
      interval: 10s
      timeout: 3s
      retries: 5
      start_period: 5s
    security_opt:
      - no-new-privileges:true
    deploy:
      resources:
        limits:
          cpus: "0.25"
          memory: 128M

secrets:
  db_password:
    file: ./secrets/db_password.txt
  redis_password:
    file: ./secrets/redis_password.txt
  redis_users_acl:
    file: ./secrets/redis_users.acl

volumes:
  db-data:
  redis-data:
```

What changed from stage 2:

- **worker:** built from the same Dockerfile with `target: worker`. It has no HTTP port, so its healthcheck checks that it touched `/run/worker/heartbeat` in the last 30 seconds. That folder is a `tmpfs`, because the container is read-only.
- **redis:** gets its password from the `redis_users_acl` secret. Its healthcheck reads `redis_password` into `REDISCLI_AUTH`, so the password stays off the command line.
- **adminer:** in the `dev` profile, so plain `docker compose up` doesn't start it. It's published on `127.0.0.1` only.
- **api** and **worker** list only the secrets they use and wait for both `db` and `redis` to be healthy.

## 9. Networking between containers

This section says how the containers find each other, how ports work, and what to do when a service restarts. Everything here runs on one machine.

**Reach other services by service name.** Compose puts every service on one network and gives each a DNS name equal to its service name. The api reaches Postgres at `db:5432` and Redis at `redis:6379`.

- Never use `localhost` or `127.0.0.1` inside a container to reach another service. Inside a container, localhost is that container itself, so the connection fails. This is why the settings in section 10 default to `db` and `redis`, not `localhost`.
- Don't set `container_name`, hard-code IP addresses, or use `links:`. The service name is all you need.
- To reach something running on your own machine from a container, use `host.docker.internal`. Docker Desktop provides it; with Docker Engine inside WSL, add `extra_hosts: ["host.docker.internal:host-gateway"]` to that service.

**Ports.** `"127.0.0.1:8000:8000"` reads as host address, host port, container port: the host side comes first.

- Publishing a port is only for you, on the host. Containers talk to each other on the container port (`db:5432`) and need nothing published.
- Databases and caches publish nothing. To look at the database, use Adminer (`--profile dev`) or `docker compose exec db psql -U todo todo`.
- Two services can't publish the same host port. Change the first number, never the container port.

**First start versus later restarts.** `depends_on` with `condition: service_healthy` only orders the first `docker compose up`. If Postgres or Redis is slow or restarts later, nothing waits for it. So the app must open every connection with retry and backoff, using `connect_with_retry` from section 10 in the lifespan, and let its database pool reconnect. Never use a fixed `sleep`.

**Default: one network.** Keep the default network. For a local stack of your own code and pinned official images it is enough, and it is the simplest to debug.

**Optional: two networks. Ask the human before switching.** Stop and ask first, and say what changes. In this layout `db`, `redis` and `worker` sit on an internal `backend` network that has no internet access and can't be reached from `frontend`; `api` and `adminer` join both, because they publish ports and need the database.

```mermaid
flowchart LR
  you[Your browser] --> api
  you --> adminer
  subgraph frontend
    api
    adminer
  end
  subgraph backend [backend, internal]
    db[(db)]
    redis[(redis)]
    worker
  end
  api --> db
  api --> redis
  adminer --> db
  worker --> db
  worker --> redis
```

If the human says yes, add these keys to the stage 3 file (keep everything else as it is):

```yaml
services:
  api:
    networks:
      - frontend
      - backend
  worker:
    networks:
      - backend
  db:
    networks:
      - backend
  redis:
    networks:
      - backend
  adminer:
    networks:
      - frontend
      - backend

networks:
  frontend: {}
  backend:
    internal: true
```

What it costs: a service only on `backend` can't reach the internet, so a worker that calls an outside API must also join `frontend`. A service that publishes a port must be on a network that isn't internal. The stage 3 file with these keys added passes `docker compose config`.

## 10. App code the stack expects

This section shows the small additions to the FastAPI app that the stack relies on. All of it passes the strict ruff, ty and pytest settings from the README.

The app reads each secret from the path it's given. `src/todo_api/settings.py`:

```python
"""Application settings, read from environment variables."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def read_secret(path: Path) -> SecretStr:
    """Read one secret from a file, such as /run/secrets/<name>."""
    return SecretStr(path.read_text(encoding="utf-8").strip())


class Settings(BaseSettings):
    """Settings for the API. Each field reads the env var APP_<FIELD_NAME>."""

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    app_name: str = "todo-api"
    shows_api_docs: bool = False
    database_host: str = "db"
    database_name: str = "todo"
    database_user: str = "todo"
    database_password_file: Path = Path("/run/secrets/db_password")
    redis_host: str = "redis"
    redis_password_file: Path = Path("/run/secrets/redis_password")
```

The hosts default to the service names `db` and `redis`, so a missing setting still points at the right container instead of `localhost`. Call `read_secret(settings.database_password_file)` where you build the database connection. It returns a `SecretStr`, which prints as `**********`, so it can't leak into logs by accident.

Wrap every connection the lifespan opens in `connect_with_retry`, so the app survives a database or cache that starts slowly. `src/todo_api/retry.py`:

```python
"""Retry a connection with backoff, for services that start or restart after the app."""

from collections.abc import Awaitable, Callable

import anyio


async def connect_with_retry[T](
    connect: Callable[[], Awaitable[T]],
    *,
    attempts: int = 10,
    first_delay: float = 0.5,
    max_delay: float = 10.0,
) -> T:
    """Call connect until it succeeds, doubling the wait after each failure.

    Args:
        connect: An async function that opens the connection.
        attempts: How many times to try before giving up.
        first_delay: Seconds to wait after the first failure.
        max_delay: The longest wait between tries.

    Raises:
        OSError: The last connection error, if every attempt fails.

    """
    delay = first_delay
    for attempt in range(1, attempts + 1):
        try:
            return await connect()
        except OSError:
            if attempt == attempts:
                raise
            await anyio.sleep(delay)
            delay = min(delay * 2, max_delay)
    msg = "attempts must be at least 1"
    raise ValueError(msg)
```

For example: `engine_connection = await connect_with_retry(open_database)`, where `open_database` is your async function that connects.

The `api` healthcheck calls `GET /health`. `src/todo_api/health.py`, included in `create_app()` with `app.include_router(health_router)`:

```python
"""Health check route, used by the container healthcheck."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthRead(BaseModel):
    """Body of GET /health."""

    status: str


@router.get("/health")
async def health() -> HealthRead:
    """Report that the app is up."""
    return HealthRead(status="ok")
```

The `worker` target runs `python -m todo_api.worker`. `src/todo_api/worker.py`:

```python
"""Background worker. Run with: python -m todo_api.worker."""

import anyio

HEARTBEAT_FILE = anyio.Path("/run/worker/heartbeat")  # a tmpfs in the container
HEARTBEAT_SECONDS = 10


async def run() -> None:
    """Do one round of background work, then update the heartbeat, forever."""
    while True:
        # Replace this comment with one round of real work, such as handling a queued job.
        await HEARTBEAT_FILE.touch()
        await anyio.sleep(HEARTBEAT_SECONDS)


if __name__ == "__main__":
    anyio.run(run)
```

Tests for the secret reader, with a fake value, and for the retry helper:

```python
from pathlib import Path

from todo_api.settings import read_secret


def test_read_secret_strips_the_trailing_newline(tmp_path: Path) -> None:
    secret_file = tmp_path / "db_password"
    secret_file.write_text("FAKEFAKEFAKE-test-password\n", encoding="utf-8")
    assert read_secret(secret_file).get_secret_value() == "FAKEFAKEFAKE-test-password"
```

```python
import pytest

from todo_api.retry import connect_with_retry

pytestmark = pytest.mark.anyio


class FlakyConnection:
    def __init__(self, failures: int) -> None:
        self.failures_left = failures
        self.calls = 0

    async def connect(self) -> str:
        self.calls += 1
        if self.failures_left > 0:
            self.failures_left -= 1
            msg = "connection refused"
            raise ConnectionRefusedError(msg)
        return "connected"


async def test_connect_with_retry_succeeds_when_the_service_comes_up_late() -> None:
    flaky = FlakyConnection(failures=2)
    result = await connect_with_retry(flaky.connect, first_delay=0)
    assert result == "connected"
    assert flaky.calls == 3


async def test_connect_with_retry_raises_when_every_attempt_fails() -> None:
    flaky = FlakyConnection(failures=5)
    with pytest.raises(ConnectionRefusedError, match="connection refused"):
        await connect_with_retry(flaky.connect, attempts=3, first_delay=0)
    assert flaky.calls == 3
```

## 11. Run and check

This section gives the commands, in the order to use them.

| Purpose | Command |
|---|---|
| Check the file and see the final config | `docker compose config` |
| Build local images and start, waiting until healthy | `docker compose up -d --build --wait` |
| Also start dev-only services | `docker compose --profile dev up -d --build --wait` |
| See status and health | `docker compose ps` |
| Follow one service's logs | `docker compose logs -f api` |
| Stop and remove containers, keep data | `docker compose down` |

Run `docker compose config` after every change to `compose.yaml`. It fails on a bad key or a missing required setting. Its output shows `environment:` values, which is one more reason they must never hold secrets. `docker compose down -v` also deletes the named volumes, and with them the database; only use it when you mean to.

## 12. WSL notes

This section covers what differs on Windows with WSL.

- Use Docker Desktop with the WSL 2 backend and turn on integration for your distro (Settings, Resources, WSL integration), or install Docker Engine inside the distro. Not both.
- Keep the project in the Linux filesystem (`~/code/...`), not under `/mnt/c/`. Builds and volumes are much faster there, and Linux file permissions such as `chmod 700 secrets` only work there.
- `127.0.0.1:8000` in WSL is reachable from your Windows browser at `http://localhost:8000`.
- Save files with Linux line endings (LF). A secret file with a Windows line ending carries a stray carriage return into the password.

## 13. Dos and don'ts

- ✅ Pin every image tag, and build your own code from a Dockerfile with a named `target`.
- ✅ Pass secrets as files under `/run/secrets`, and pass the app the path.
- ✅ Give every service a healthcheck, wait on `service_healthy`, and still retry connections with backoff.
- ✅ Run your own containers as non-root, read-only, with all capabilities dropped.
- ✅ Commit `.env.example`; keep `.env` and `secrets/` out of git and out of images.
- ✅ Use `FAKEFAKEFAKE` in every fake secret for tests and CI.
- ❌ Don't write `version:`, and don't run `docker-compose`.
- ❌ Don't use `latest` or unpinned images.
- ❌ Don't put secrets in `environment:`, `.env`, build args, `ENV`, `command:` or logs.
- ❌ Don't publish database or cache ports, or any port on `0.0.0.0`.
- ❌ Don't use a fixed `sleep` or plain `depends_on` instead of healthchecks.
- ❌ Don't use `localhost` inside a container to reach another service; use its service name.
- ❌ Don't switch to the two-network layout, or add privileged mode or host networking, without the human's yes.

## 14. Checklist

- [ ] The file is `compose.yaml`, starts with `name:`, and has no `version:`.
- [ ] Every pulled image has an exact tag; local services use `build:` with a `target`.
- [ ] Every service has a healthcheck, resource limits and `no-new-privileges`.
- [ ] Every `depends_on` uses `condition: service_healthy`.
- [ ] Your own services run as a non-root user, `read_only`, with `cap_drop: [ALL]`.
- [ ] Only browser-facing ports are published, on `127.0.0.1`; services reach each other by service name and container port.
- [ ] The app opens database and cache connections with retry and backoff.
- [ ] The stack uses the default network, unless the human said yes to the two-network layout.
- [ ] Every secret is a file in `secrets/`, declared in `secrets:`, read from `/run/secrets`.
- [ ] No secret value appears in `docker compose config` output, the Dockerfile or the image.
- [ ] `.env` and `secrets/` are in `.gitignore` and `.dockerignore`; `.env.example` is committed.
- [ ] `docker compose config` passes.

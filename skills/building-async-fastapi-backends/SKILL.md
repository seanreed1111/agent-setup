---
name: building-async-fastapi-backends
description: Read this when you build or change a FastAPI backend: adding a resource, route, schema, service, repository, settings field, lifespan object or outbound httpx2 call, or testing endpoints through HTTP. It fixes the file layout, the rules for each layer, async rules, pinned versions and a full worked example. Skip it for non-web Python code, CLIs and libraries, and for Docker work (see writing-docker-compose-files-with-protected-secrets).
---

# Building async FastAPI backends

This guide tells a coding agent how to build a small, well-structured async backend with FastAPI. It gives one fixed layout, the rules for each layer, how to test through HTTP with the Gherkin to plain pytest flow from `create-gherkin-features` and `writing-pytest-tests-from-gherkin-features`, and a complete worked example that passes the strict gate.

Follow every rule. If a rule blocks you, stop and ask.

## Contents

1. [Versions](#1-versions)
2. [The layout](#2-the-layout)
3. [What each layer may do](#3-what-each-layer-may-do)
4. [Async all the way](#4-async-all-the-way)
5. [Settings](#5-settings)
6. [Lifespan and dependencies](#6-lifespan-and-dependencies)
7. [Requests, responses and errors](#7-requests-responses-and-errors)
8. [Outbound HTTP with httpx2](#8-outbound-http-with-httpx2)
9. [Testing](#9-testing)
10. [Worked example](#10-worked-example)
11. [Run it](#11-run-it)
12. [Dos and don'ts](#12-dos-and-donts)
13. [Checklist](#13-checklist)

## 1. Versions

This section lists the packages. Install the latest versions with `uv add`; don't pin them. The worked example was tested with the versions in the table, which were the latest on PyPI on 2026-12-19. If a newer version breaks the example, check the installed source (`AGENTS.md` section 5) and fix the code to fit it.

| Package | Tested with | Used for |
|---|---|---|
| fastapi | 0.168.3 | The web framework |
| pydantic | 2.14.4 | Request and response models |
| pydantic-settings | 2.16.4 | Settings from environment variables |
| httpx2 | 2.18.1 | Outbound HTTP, and the test client |
| uvicorn | 0.58.0 | Running the server |
| anyio | 4.16.0 (dev) | Running async tests with pytest |

Run `date +%F` first, as `AGENTS.md` requires, then add them yourself:

```bash
uv add fastapi pydantic pydantic-settings httpx2 uvicorn
uv add --dev anyio
```

## 2. The layout

This section fixes where every file goes. Use this layout exactly. Add a new folder like `todos/` for each new resource; don't invent other folders.

```text
src/<package>/
  main.py           # create_app() and the lifespan: the only place objects are built
  settings.py       # Settings (pydantic-settings)
  dependencies.py   # AppServices and the Depends functions
  todos/            # one folder per resource
    router.py       # HTTP routes: thin handlers only
    schemas.py      # Pydantic request and response models
    service.py      # business rules, no HTTP
    models.py       # domain dataclasses and domain errors
    repository.py   # storage Protocol and its implementation
  tests/            # inside the package, never a top-level tests/; has __init__.py
    conftest.py     # app and client fixtures
    features/todos.feature
    test_todos.py
```

Tests live in `src/<package>/tests/`, so they ship with the source tree but never in the wheel or sdist: `pyproject.toml` excludes `**/tests` from both.

Build it over several small cycles (settings and app factory first, then one route at a time), so each change stays inside the size limit in AGENTS.md.

## 3. What each layer may do

This section says what code belongs in which file. Keep to it; a handler full of logic is the most common mistake.

| Layer | Does | Never does |
|---|---|---|
| `router.py` | Parse the request, call one service method, turn domain errors into `HTTPException`, return a schema | Business rules, storage calls, building services by hand |
| `schemas.py` | Define request and response shapes with validation | Logic, database code |
| `service.py` | Business rules; raises domain errors | Import FastAPI, return HTTP codes, know about requests |
| `models.py` | Plain dataclasses and domain errors | Import FastAPI, Pydantic or a database library |
| `repository.py` | Store and load domain objects | Business rules |
| `dependencies.py` | Hand route handlers what the lifespan built | Create long-lived objects |
| `main.py` | Build every long-lived object once, wire routers | Route handlers, business rules |

## 4. Async all the way

This section keeps the server from freezing. One blocking call inside `async def` stops every request on that worker.

- Write every route handler, service method and repository method as `async def`, and `await` every call into them.
- Never call blocking code from `async def`: no `time.sleep`, no `requests`, no sync database drivers, no large synchronous file reads.
- For outbound HTTP use `httpx2.AsyncClient` (section 8).
- For a real database use SQLAlchemy 2.1.10 with its async engine and the asyncpg 0.32.0 driver for PostgreSQL (aiosqlite 0.22.1 for SQLite). Ask before adding them.
- If you truly must call a blocking library, wrap it: `await anyio.to_thread.run_sync(blocking_function, arg)`, and mention it in your report.

## 5. Settings

This section puts all configuration in one typed class.

- All config comes from one `Settings(BaseSettings)` class with an env prefix, read once in `create_app()`.
- Never read `os.environ` anywhere else.
- An option with only two choices is a `bool` whose name reads true when on, with `False` as the safe default: `shows_api_docs: bool = False` is set by `APP_SHOWS_API_DOCS=true`. No negative names like `disable_docs`.
- Tests build `Settings(...)` directly and pass it to `create_app()`, so they never depend on the environment.

## 6. Lifespan and dependencies

This section says where objects are created and how handlers get them.

- Build every long-lived object (repository, database engine, `httpx2.AsyncClient`) once, inside the lifespan in `main.py`. Close it there too, with `async with`.
- Put them in one frozen `AppServices` dataclass on `app.state.services`. No module-level clients, caches, lists or dicts: no global mutable state.
- Handlers get what they need with `Depends`, always through an `Annotated` alias such as `TodoServiceDep = Annotated[TodoService, Depends(get_todo_service)]`.
- Use a `typing.Protocol` only for a dependency that really has more than one implementation, such as storage (in-memory now, a database later). Don't wrap everything in Protocols.
- `app.state` is untyped, so `get_services` narrows it with `isinstance` and raises if it's missing.

## 7. Requests, responses and errors

This section fixes the shape of every endpoint.

- Every request body is a Pydantic model with field limits (`Field(min_length=1, max_length=200)`) and `extra="forbid"`. Add `str_strip_whitespace=True` to its `model_config` too, so a text field of only spaces fails `min_length` instead of being saved as empty.
- Every handler has a return type that is a Pydantic model or a list of them. FastAPI uses it as the response model, so nothing extra leaks out. Set `response_model=` only when the return type has to differ.
- Never return a domain object, a dict or an ORM row directly. Convert with `Schema.model_validate(obj)` (the schema has `from_attributes=True`).
- Give every non-200 success an explicit code: `status_code=status.HTTP_201_CREATED` on create.
- Services raise domain errors (`TodoNotFoundError`). Only the router turns them into `HTTPException` with a `status.HTTP_...` constant, using `raise ... from error`.
- Don't handle validation yourself: FastAPI returns 422 when a body doesn't match its model.

## 8. Outbound HTTP with httpx2

This section shows how to call another service.

- Create one `httpx2.AsyncClient` in the lifespan, with a `base_url` and a `timeout`, and close it on shutdown. Never create a client per request.
- Wrap each outside service in a small class that takes the client, calls `raise_for_status()`, and validates the reply into a Pydantic model.
- In tests, pass an `httpx2.AsyncClient(transport=httpx2.MockTransport(handler))` instead of the real one, so tests never touch the network.

The lifespan part:

```python
"""Lifespan that creates one shared httpx2.AsyncClient."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx2
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Create the outbound client once and close it on shutdown."""
    async with httpx2.AsyncClient(base_url="https://weather.example", timeout=10.0) as http_client:
        app.state.http_client = http_client
        yield
```

A client class for one outside service:

```python
"""Outbound calls to a weather service."""

import httpx2
from pydantic import BaseModel


class Forecast(BaseModel):
    """The part of the weather service's reply we use."""

    city: str
    temperature_c: float


class WeatherClient:
    """Wraps the shared httpx2.AsyncClient for one outside service."""

    def __init__(self, http_client: httpx2.AsyncClient) -> None:
        """Use the client the lifespan created."""
        self._http = http_client

    async def forecast(self, city: str) -> Forecast:
        """Fetch today's forecast for a city."""
        response = await self._http.get("/forecast", params={"city": city})
        response.raise_for_status()
        return Forecast.model_validate(response.json())
```

To use it in the app, add `http_client: httpx2.AsyncClient` to `AppServices`, set it in the lifespan as above, and build `WeatherClient(services.http_client)` in a `Depends` function, the same way `get_todo_service` builds `TodoService`.

## 9. Testing

This section says how to test the API. The flow is the same as everywhere else: write the feature file with `create-gherkin-features`, get the human's approval, write the tests with `writing-pytest-tests-from-gherkin-features`, prove they fail, then write the code. This section adds only what is specific to HTTP.

### The feature file stays in domain words

Steps never mention URLs, HTTP methods, status codes or JSON. Write "When I read todo 99" and "Then the read is refused because todo 99 is not found", not "When I GET /todos/99" and "Then the status is 404". The test decides which request a `When` sends and what a `Then` means in HTTP.

### How the tests talk to the app

- Test through HTTP, the way a client would. Use the `client` fixture from `src/todo_api/tests/conftest.py`: it builds a fresh app per test, runs its lifespan, and connects an `httpx2.AsyncClient` to it with `httpx2.ASGITransport`, so no server or network is needed. `ASGITransport` doesn't run the lifespan by itself; the fixture does that with `app.router.lifespan_context(app)`.
- Mark async test modules with `pytestmark = pytest.mark.anyio`.
- The `Background` fixture takes `client` and returns it after any setup the `Background` asks for. When the `Background` is only "there are no <things> yet", a fresh app already gives that, so the fixture just returns `client`.
- `Given` steps set things up through the API too (for example, create a todo first). Don't reach into the repository.
- A `When` is one request. Store the response: `response = await api.post(...)`.

### What each kind of `Then` asserts

Each `Then` line is still one assert. Check the status code and the whole body together, as a tuple, so a wrong code or a wrong body fails the same line:

| The `Then` says | The test asserts |
|---|---|
| Something is created | `assert (response.status_code, response.json()) == (201, {<whole body>})` |
| I get something | `assert (response.status_code, response.json()) == (200, {<whole body>})` |
| A request is refused because something is not found | `assert (response.status_code, response.json()) == (404, {"detail": "<message>"})` |
| A request is refused as invalid input | `assert response.status_code == 422` only. FastAPI writes the 422 body, and its exact shape is framework detail. |
| Something is still unchanged | Read it back through the API: `assert (await api.get("/todos")).json() == []` |

- The body is always a literal written out in full, never single keys. The one exception is a value the test itself sent, such as a title built as `"x" * length`: store it in a variable in the `When` and reuse that variable in the expected body.
- With the three `TodoService` methods stubbed as `raise NotImplementedError`, all 8 tests below fail with `NotImplementedError` (the refusal tests reach it when they read the list back). With the real code, all pass.

`src/todo_api/tests/features/todos.feature`:

```gherkin
@todos
Feature: Todos API
  Clients keep a list of todos that they can add to and read back.

  Background:
    Given there are no todos yet

  Rule: A new todo gets the next id and starts not done

    Scenario: Creating a todo stores it as not done
      When I create a todo titled "Buy milk"
      Then todo 1 is created titled "Buy milk" and not done

  Rule: A stored todo can be read back by its id

    Scenario: Reading a stored todo returns it
      Given a todo titled "Buy milk"
      When I read todo 1
      Then I get todo 1 titled "Buy milk" and not done

    Scenario: Reading a todo that does not exist is refused
      When I read todo 99
      Then the read is refused because todo 99 is not found

  Rule: A title has 1 to 200 characters, not counting spaces at either end

    Scenario Outline: Title at the length limits is accepted
      When I create a todo whose title is the letter "x" repeated <length> times
      Then todo 1 is created with that title and not done

      Examples:
        | length |
        | 1      |
        | 200    |

    Scenario Outline: Title outside the length limits is refused
      When I create a todo whose title is the letter "x" repeated <length> times
      Then the todo is refused as an invalid title
      And there are still no todos

      Examples:
        | length |
        | 0      |
        | 201    |

    Scenario: Title of only spaces is refused
      When I create a todo titled "   "
      Then the todo is refused as an invalid title
      And there are still no todos
```

## 10. Worked example

This section is the complete app and its tests. Together they pass the strict ruff, ty and pytest settings from the README (ruff 0.17.8, ty 1.5.0, pytest 9.2.0) with the versions in section 1. Swap `todo_api` for your package name.

`src/todo_api/settings.py`:

```python
"""Application settings, read from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings for the API. Each field reads the env var APP_<FIELD_NAME>."""

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    app_name: str = "todo-api"
    shows_api_docs: bool = False
```

`src/todo_api/todos/models.py`:

```python
"""Domain model for todos: plain data, no web or database code."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Todo:
    """A todo item."""

    id: int
    title: str
    done: bool


class TodoNotFoundError(Exception):
    """Raised when no todo has the requested id."""

    def __init__(self, todo_id: int) -> None:
        """Create the error for one id.

        Args:
            todo_id: The id that was not found.

        """
        super().__init__(f"todo {todo_id} not found")
        self.todo_id = todo_id
```

`src/todo_api/todos/repository.py`:

```python
"""Storage for todos, behind a Protocol so a real database can replace it."""

from typing import Protocol

from todo_api.todos.models import Todo


class TodoRepository(Protocol):
    """What the service needs from storage."""

    async def add(self, title: str) -> Todo:
        """Store a new todo and return it."""
        ...

    async def get(self, todo_id: int) -> Todo | None:
        """Return the todo with this id, or None."""
        ...

    async def list_all(self) -> list[Todo]:
        """Return every todo, oldest first."""
        ...


class InMemoryTodoRepository:
    """A TodoRepository that keeps todos in a dict. One instance per app."""

    def __init__(self) -> None:
        """Start with no todos."""
        self._todos: dict[int, Todo] = {}
        self._next_id = 1

    async def add(self, title: str) -> Todo:
        """Store a new todo and return it."""
        todo = Todo(id=self._next_id, title=title, done=False)
        self._todos[todo.id] = todo
        self._next_id += 1
        return todo

    async def get(self, todo_id: int) -> Todo | None:
        """Return the todo with this id, or None."""
        return self._todos.get(todo_id)

    async def list_all(self) -> list[Todo]:
        """Return every todo, oldest first."""
        return list(self._todos.values())
```

`src/todo_api/todos/service.py`:

```python
"""Business rules for todos. Knows nothing about HTTP."""

from todo_api.todos.models import Todo, TodoNotFoundError
from todo_api.todos.repository import TodoRepository


class TodoService:
    """Creates and reads todos."""

    def __init__(self, repository: TodoRepository) -> None:
        """Create the service.

        Args:
            repository: Where todos are stored.

        """
        self._repository = repository

    async def create(self, title: str) -> Todo:
        """Create a todo with a trimmed title."""
        return await self._repository.add(title.strip())

    async def get(self, todo_id: int) -> Todo:
        """Return one todo.

        Raises:
            TodoNotFoundError: If no todo has this id.

        """
        todo = await self._repository.get(todo_id)
        if todo is None:
            raise TodoNotFoundError(todo_id)
        return todo

    async def list_all(self) -> list[Todo]:
        """Return every todo."""
        return await self._repository.list_all()
```

`src/todo_api/todos/schemas.py`:

```python
"""Request and response bodies for the todos API."""

from pydantic import BaseModel, ConfigDict, Field


class TodoCreate(BaseModel):
    """Body of POST /todos."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)


class TodoRead(BaseModel):
    """A todo as the API returns it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    done: bool
```

`src/todo_api/dependencies.py`:

```python
"""Objects created once at startup, and how route handlers get them."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from todo_api.settings import Settings
from todo_api.todos.repository import TodoRepository
from todo_api.todos.service import TodoService


@dataclass(frozen=True, slots=True)
class AppServices:
    """Everything the lifespan creates. Stored once on app.state.services."""

    settings: Settings
    todo_repository: TodoRepository


def get_services(request: Request) -> AppServices:
    """Return the objects the lifespan stored on the app."""
    services = request.app.state.services
    if not isinstance(services, AppServices):
        msg = "app.state.services is missing; was the app built with create_app()?"
        raise TypeError(msg)
    return services


def get_todo_service(
    services: Annotated[AppServices, Depends(get_services)],
) -> TodoService:
    """Build a TodoService for one request."""
    return TodoService(services.todo_repository)


TodoServiceDep = Annotated[TodoService, Depends(get_todo_service)]
```

`src/todo_api/todos/router.py`:

```python
"""HTTP routes for todos. Each handler only translates between HTTP and the service."""

from fastapi import APIRouter, HTTPException, status

from todo_api.dependencies import TodoServiceDep
from todo_api.todos.models import TodoNotFoundError
from todo_api.todos.schemas import TodoCreate, TodoRead

router = APIRouter(prefix="/todos", tags=["todos"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_todo(body: TodoCreate, service: TodoServiceDep) -> TodoRead:
    """Create a todo."""
    todo = await service.create(body.title)
    return TodoRead.model_validate(todo)


@router.get("")
async def list_todos(service: TodoServiceDep) -> list[TodoRead]:
    """List every todo."""
    todos = await service.list_all()
    return [TodoRead.model_validate(todo) for todo in todos]


@router.get("/{todo_id}")
async def get_todo(todo_id: int, service: TodoServiceDep) -> TodoRead:
    """Return one todo, or 404."""
    try:
        todo = await service.get(todo_id)
    except TodoNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return TodoRead.model_validate(todo)
```

`src/todo_api/main.py`:

```python
"""App factory and lifespan: the only place objects are created and wired."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from todo_api.dependencies import AppServices
from todo_api.settings import Settings
from todo_api.todos.repository import InMemoryTodoRepository
from todo_api.todos.router import router as todos_router


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Tests pass their own Settings; production reads the environment."""
    resolved = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.services = AppServices(
            settings=resolved,
            todo_repository=InMemoryTodoRepository(),
        )
        yield

    app = FastAPI(
        title=resolved.app_name,
        lifespan=lifespan,
        docs_url="/docs" if resolved.shows_api_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if resolved.shows_api_docs else None,
    )
    app.include_router(todos_router)
    return app
```

`src/todo_api/tests/conftest.py`:

```python
"""Shared fixtures: a fresh app and an async client per test."""

from collections.abc import AsyncIterator

import httpx2
import pytest

from todo_api.main import create_app
from todo_api.settings import Settings


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio."""
    return "asyncio"


@pytest.fixture
async def client() -> AsyncIterator[httpx2.AsyncClient]:
    """An HTTP client wired straight to a fresh app, with its lifespan running."""
    app = create_app(Settings(app_name="todo-api-test"))
    transport = httpx2.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx2.AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        yield client
```

`src/todo_api/tests/test_todos.py`:

```python
"""Tests for src/todo_api/tests/features/todos.feature."""

import httpx2
import pytest

pytestmark = pytest.mark.anyio


@pytest.fixture
def api(client: httpx2.AsyncClient) -> httpx2.AsyncClient:
    """Background: there are no todos yet."""
    return client


async def test_creating_a_todo_stores_it_as_not_done(api: httpx2.AsyncClient) -> None:
    """Scenario: Creating a todo stores it as not done."""
    # Given there are no todos yet (Background)
    # When I create a todo titled "Buy milk"
    response = await api.post("/todos", json={"title": "Buy milk"})
    # Then todo 1 is created titled "Buy milk" and not done
    assert (response.status_code, response.json()) == (
        201,
        {"id": 1, "title": "Buy milk", "done": False},
    )


async def test_reading_a_stored_todo_returns_it(api: httpx2.AsyncClient) -> None:
    """Scenario: Reading a stored todo returns it."""
    # Given there are no todos yet (Background)
    # Given a todo titled "Buy milk"
    await api.post("/todos", json={"title": "Buy milk"})
    # When I read todo 1
    response = await api.get("/todos/1")
    # Then I get todo 1 titled "Buy milk" and not done
    assert (response.status_code, response.json()) == (
        200,
        {"id": 1, "title": "Buy milk", "done": False},
    )


async def test_reading_a_todo_that_does_not_exist_is_refused(api: httpx2.AsyncClient) -> None:
    """Scenario: Reading a todo that does not exist is refused."""
    # Given there are no todos yet (Background)
    # When I read todo 99
    response = await api.get("/todos/99")
    # Then the read is refused because todo 99 is not found
    assert (response.status_code, response.json()) == (404, {"detail": "todo 99 not found"})


@pytest.mark.parametrize(
    "length",
    [
        pytest.param(1, id="at-the-minimum"),
        pytest.param(200, id="at-the-maximum"),
    ],
)
async def test_title_at_the_length_limits_is_accepted(api: httpx2.AsyncClient, length: int) -> None:
    """Scenario Outline: Title at the length limits is accepted."""
    # Given there are no todos yet (Background)
    # When I create a todo whose title is the letter "x" repeated <length> times
    title = "x" * length
    response = await api.post("/todos", json={"title": title})
    # Then todo 1 is created with that title and not done
    assert (response.status_code, response.json()) == (
        201,
        {"id": 1, "title": title, "done": False},
    )


@pytest.mark.parametrize(
    "length",
    [
        pytest.param(0, id="below-the-minimum"),
        pytest.param(201, id="above-the-maximum"),
    ],
)
async def test_title_outside_the_length_limits_is_refused(
    api: httpx2.AsyncClient, length: int
) -> None:
    """Scenario Outline: Title outside the length limits is refused."""
    # Given there are no todos yet (Background)
    # When I create a todo whose title is the letter "x" repeated <length> times
    response = await api.post("/todos", json={"title": "x" * length})
    # Then the todo is refused as an invalid title
    assert response.status_code == 422
    # And there are still no todos
    assert (await api.get("/todos")).json() == []


async def test_title_of_only_spaces_is_refused(api: httpx2.AsyncClient) -> None:
    """Scenario: Title of only spaces is refused."""
    # Given there are no todos yet (Background)
    # When I create a todo titled "   "
    response = await api.post("/todos", json={"title": "   "})
    # Then the todo is refused as an invalid title
    assert response.status_code == 422
    # And there are still no todos
    assert (await api.get("/todos")).json() == []
```

The `__init__.py` files in `src/todo_api/` and `src/todo_api/todos/` are empty.

## 11. Run it

This section starts the server locally.

```bash
APP_SHOWS_API_DOCS=true uv run uvicorn todo_api.main:create_app --factory --reload
```

`--factory` tells uvicorn to call `create_app()`. With `APP_SHOWS_API_DOCS=true`, the interactive docs are at `http://127.0.0.1:8000/docs`; without it they're off.

## 12. Dos and don'ts

- ✅ Keep handlers to: parse, call one service method, map errors, return a schema.
- ✅ Build long-lived objects once in the lifespan and close them there.
- ✅ Use `Annotated[..., Depends(...)]` for everything a handler needs.
- ✅ Give every request and response a Pydantic model, and every create a 201.
- ✅ Test through `httpx2.ASGITransport` with a fresh app per test.
- ❌ Don't call blocking code (`time.sleep`, `requests`, sync drivers) inside `async def`.
- ❌ Don't create an `httpx2.AsyncClient` per request or at module level.
- ❌ Don't keep state in module-level variables.
- ❌ Don't put business rules in routers or HTTP codes in services.
- ❌ Don't put URLs, HTTP methods or status codes in feature files.
- ❌ Don't return dicts, domain objects or ORM rows from handlers.
- ❌ Don't read `os.environ` outside `Settings`.
- ❌ Don't add a Protocol for something with only one implementation.

## 13. Checklist

- [ ] Files follow the layout in section 2, one folder per resource.
- [ ] Every handler is `async def`, thin, and returns a Pydantic model or a list of them.
- [ ] No blocking calls inside `async def`.
- [ ] Every long-lived object is built and closed in the lifespan; no global mutable state.
- [ ] Config comes only from `Settings`; two-choice options are positive `bool`s defaulting to `False`.
- [ ] Domain errors become `HTTPException` only in the router, with explicit status codes.
- [ ] The feature file has no URLs, HTTP methods, status codes or JSON.
- [ ] Every scenario has a test that checks the status code and the whole JSON body in one assert (the status code only, for a 422).
- [ ] Every test failed first because the behavior was missing.
- [ ] The full gate passes.

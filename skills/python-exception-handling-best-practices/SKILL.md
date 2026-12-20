---
name: python-exception-handling-best-practices
description: Read this when you raise, catch, wrap or log errors, write a custom exception class, turn an outside service's failures into domain errors, map errors to HTTP codes, or test that code raises. It gives the rules, the async and logging details, and a worked example that passes the strict gate. Skip it when the task raises or handles no errors.
---

# Python exception handling

This guide tells a coding agent how to raise, catch and test errors in these repos. It fits the async FastAPI layout in `building-async-fastapi-backends` and the strict ruff, ty and pytest settings from the README, and ends with a worked example that passes the gate.

Follow every rule. If a rule blocks you, stop and ask.

## Contents

1. [The short version](#1-the-short-version)
2. [Raising](#2-raising)
3. [Your own error classes](#3-your-own-error-classes)
4. [Catching](#4-catching)
5. [Wrapping and re-raising](#5-wrapping-and-re-raising)
6. [Cleanup](#6-cleanup)
7. [Async code](#7-async-code)
8. [Logging](#8-logging)
9. [Where errors become HTTP codes](#9-where-errors-become-http-codes)
10. [Testing errors](#10-testing-errors)
11. [Worked example](#11-worked-example)
12. [Dos and don'ts](#12-dos-and-donts)
13. [Checklist](#13-checklist)

## 1. The short version

This section is the whole guide in six lines.

- Raise the most specific error that fits, with a message that names the bad value.
- Catch only an error you can do something useful about, in the smallest `try` block that can raise it.
- When you turn one error into another, chain it: `raise NewError(...) from error`.
- Let everything else go up. It is caught once, at the edge (a route handler, the worker loop), and logged there.
- Use `with` and `async with` for anything that must be closed.
- Test each error with its exact class and `match=`.

## 2. Raising

This section says what to raise and how to word it.

- Bad input to a function: `ValueError` (wrong value) or `TypeError` (wrong type). A broken rule of the domain: your own error class (section 3).
- Never `raise Exception(...)` or `raise RuntimeError(...)` for something a caller might want to handle on its own.
- Put the message in a variable first, then raise. Ruff's `EM` rules require it, and it keeps the traceback readable:

  ```python
  if amount <= 0:
      msg = f"amount must be positive, got {amount}"
      raise ValueError(msg)
  ```

- Say what failed and with which value: `"todo 99 not found"`, not `"error"` or `"invalid input"`.
- Never put a password, token or key in a message. Error messages end up in logs and HTTP responses.
- Never use `assert` to check input in `src/`. `python -O` removes asserts, and ruff's `S101` flags them.
- If a missing value is normal, return `None` and let the caller check (`dict.get`, `repository.get`). Raise only when it really is an error for this caller: the repository returns `None`, and the service raises `TodoNotFoundError`.

## 3. Your own error classes

This section says when to make an error class and what it looks like.

- Make one when a caller will catch that case on its own (a 404 versus a 503), or needs data from it (`error.todo_id`). Otherwise use a built-in.
- Give the package one base class, and subclass it for each case. Code at the edge can then catch the whole family.
- Name it `<Something>Error`, give it a docstring, and build its message in `__init__` from typed arguments. Store those arguments as attributes.
- Domain errors live with the domain code (`todos/models.py`) and never import FastAPI, Pydantic or httpx2. The router decides what HTTP code they become.

```python
class TodoApiError(Exception):
    """Base class for this package's own errors."""


class TodoNotFoundError(TodoApiError):
    """Raised when no todo has the requested id."""

    def __init__(self, todo_id: int) -> None:
        """Create the error for one id."""
        super().__init__(f"todo {todo_id} not found")
        self.todo_id = todo_id
```

## 4. Catching

This section says what to catch and where.

- Name the exact classes: `except TodoNotFoundError:`, `except (KeyError, IndexError):`. Never a bare `except:`.
- Keep the `try` block to the lines that can raise what you catch. Put follow-up work after the block, or in `else:`.
- Never swallow an error (`except ...: pass`). To ignore one on purpose, write `with contextlib.suppress(SomeError):`, so the intent is clear.
- `except Exception` is allowed only at the edge, where an error would otherwise kill something long-lived, such as the worker loop in section 11. It must log with `logger.exception` and then re-raise or move on to the next job. Ruff's `BLE001` flags it anywhere else.
- Never catch `BaseException`. That would also stop Ctrl+C, `SystemExit` and task cancellation (section 7).
- Don't catch an error only to log it and raise it again. Let it go up, and let the edge log it once.

## 5. Wrapping and re-raising

This section keeps the original cause visible.

- When you turn a low-level error into a domain error, chain it: `raise WeatherUnavailableError(city, "timeout") from error`. The traceback then shows both, and tests can check `__cause__`.
- To let the same error go on after doing something, write a bare `raise`. Never `raise error`, and never build a new error with the same message.
- Use `from None` only when the original error would mislead the reader, and say why in the message. It is rare.
- Wrap only at a boundary: where your code calls a library, the network, the file system or a database. Don't wrap your own errors again at every layer.

## 6. Cleanup

This section makes sure resources are closed when something fails.

- Open files, clients, connections and locks with `with` or `async with`. They close even when an error is raised.
- Build long-lived objects (an `httpx2.AsyncClient`, a database engine) in the lifespan with `async with`, as `building-async-fastapi-backends` shows. Don't close them in `except` blocks by hand.
- Use `finally` only for cleanup that has no context manager. Never `return` from `finally`: it throws the error away.

## 7. Async code

This section covers what is different inside `async def`.

- Cancellation is an exception. When a request is cancelled or a timeout fires, anyio raises a cancellation error that is a `BaseException`, not an `Exception`. `except Exception` lets it through, which is what you want; never catch it and carry on.
- Put a time limit on outside calls with `with anyio.fail_after(seconds):`. When time runs out, it raises `TimeoutError`. Catch that where you can answer it, for example by raising a domain error.
- anyio task groups always raise an `ExceptionGroup` that holds every task's error. Catch one kind out of it with `except* SomeError as group:`, or let the group go up. `return`, `break` and `continue` aren't allowed inside an `except*` block.
- Never retry with `time.sleep`. Use `await anyio.sleep(...)`, or the `connect_with_retry` helper from `writing-docker-compose-files-with-protected-secrets`.

## 8. Logging

This section says how to log an error so it can be debugged.

- Create one logger per module: `logger = logging.getLogger(__name__)`. Never `print`.
- Inside an `except` block, log with `logger.exception(...)`. It adds the traceback for you.
- Pass values as arguments, not in an f-string: `logger.exception("job %s failed", job_id)`. Ruff's `G004` enforces it, and the string is only built if the line is logged.
- Log each error once, where it is handled, not at every layer it passes through.
- Never log secrets, tokens, passwords or a whole request body. Read secrets into `pydantic.SecretStr`, which prints as `**********`.

## 9. Where errors become HTTP codes

This section ties errors to the FastAPI layers.

| Layer | What it does with errors |
|---|---|
| `models.py` | Defines the domain errors |
| `repository.py` | Returns `None` for "not found"; lets storage errors go up |
| `service.py` and outside-service clients | Raise domain errors; wrap library errors with `from error` |
| `router.py` | Catches domain errors and raises `HTTPException` with a `status.HTTP_...` constant, `from error` |
| FastAPI | Returns 422 for a body that fails validation. Any other uncaught error becomes a 500 and is logged |

- Map "not found" to 404, "not allowed right now" to 409, and "an outside service failed" to 503 or 502. Use `str(error)` as the `detail` only when the message is safe for a client to see.
- Don't add a catch-all exception handler that turns every error into a 200 or hides it. A 500 that shows up in the logs is the right result for a bug.

## 10. Testing errors

This section says how to prove the errors work.

- Use `pytest.raises` with the exact class and `match=` on a stable part of the message. Keep only the failing call inside the `with` block.
- When the error carries data or a cause, check it after the block: `caught.value.todo_id == 99`, or `isinstance(caught.value.__cause__, httpx2.HTTPStatusError)`.
- When a `Then` says nothing changed, assert the state after the block.
- Make outside failures happen with a fake at the boundary, such as an `httpx2.MockTransport` handler that returns a 500 or raises `httpx2.ConnectError`. Never mock the code under test.
- Through HTTP, check the status code and the whole body: `response.json() == {"detail": "todo 99 not found"}`.
- Any fake secret in a test contains `FAKEFAKEFAKE` (see `gitleaks-install-instructions`).

## 11. Worked example

This section shows a client for an outside weather service that turns every way the service can fail into one of two domain errors, the route that maps them to HTTP codes, a worker loop that survives a failed job, and their tests. Together they pass the strict ruff, ty and pytest settings from the README (ruff 0.17.8, ty 1.5.0, pytest 9.2.0) with httpx2 2.18.1, fastapi 0.168.3, pydantic 2.14.4 and anyio 4.16.0. Swap `todo_api` for your package name.

`src/todo_api/errors.py`:

```python
"""The base class for every error this app raises on purpose."""


class TodoApiError(Exception):
    """Base class for this package's own errors."""
```

`src/todo_api/weather/client.py`:

```python
"""Outbound calls to a weather service, with its failures turned into domain errors."""

from http import HTTPStatus

import httpx2
from pydantic import BaseModel, ValidationError

from todo_api.errors import TodoApiError


class Forecast(BaseModel):
    """The part of the weather service's reply we use."""

    city: str
    temperature_c: float


class CityNotFoundError(TodoApiError):
    """Raised when the weather service doesn't know the city."""

    def __init__(self, city: str) -> None:
        """Create the error for one city."""
        super().__init__(f"city {city!r} not found")
        self.city = city


class WeatherUnavailableError(TodoApiError):
    """Raised when the weather service can't give a forecast right now."""

    def __init__(self, city: str, reason: str) -> None:
        """Create the error for one city, with a short reason."""
        super().__init__(f"weather for {city!r} is unavailable: {reason}")
        self.city = city
        self.reason = reason


class WeatherClient:
    """Wraps the shared httpx2.AsyncClient for one outside service."""

    def __init__(self, http_client: httpx2.AsyncClient) -> None:
        """Use the client the lifespan created."""
        self._http = http_client

    async def forecast(self, city: str) -> Forecast:
        """Fetch today's forecast for a city.

        Raises:
            CityNotFoundError: If the service doesn't know the city.
            WeatherUnavailableError: If the service is down, slow or sends a bad reply.

        """
        try:
            response = await self._http.get("/forecast", params={"city": city})
            response.raise_for_status()
        except httpx2.HTTPStatusError as error:
            status = error.response.status_code
            if status == HTTPStatus.NOT_FOUND:
                raise CityNotFoundError(city) from error
            raise WeatherUnavailableError(city, f"status {status}") from error
        except httpx2.TransportError as error:
            raise WeatherUnavailableError(city, type(error).__name__) from error
        try:
            return Forecast.model_validate_json(response.content)
        except ValidationError as error:
            raise WeatherUnavailableError(city, "unexpected reply") from error
```

What to notice: each `try` holds only the calls that can raise what it catches; `httpx2.TransportError` covers refused connections and timeouts; a reply that isn't valid JSON, or is missing a field, raises `ValidationError` from `model_validate_json`; and every new error is chained `from error`.

`src/todo_api/weather/router.py` (in a real app, `get_weather_client` lives in `dependencies.py` and builds the client from `AppServices`):

```python
"""HTTP route for the weather. The only place weather errors become HTTP codes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from todo_api.weather.client import (
    CityNotFoundError,
    Forecast,
    WeatherClient,
    WeatherUnavailableError,
)


def get_weather_client(request: Request) -> WeatherClient:
    """Stand-in for the real Depends function in dependencies.py."""
    client = request.app.state.weather_client
    if not isinstance(client, WeatherClient):
        msg = "app.state.weather_client is missing"
        raise TypeError(msg)
    return client


WeatherClientDep = Annotated[WeatherClient, Depends(get_weather_client)]

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/{city}")
async def get_weather(city: str, client: WeatherClientDep) -> Forecast:
    """Return today's forecast, 404 for an unknown city, or 503 if the service is down."""
    try:
        return await client.forecast(city)
    except CityNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except WeatherUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error
```

`src/todo_api/worker.py`, the one place `except Exception` belongs:

```python
"""Background worker. Run with: python -m todo_api.worker."""

import logging
from collections.abc import Awaitable, Callable

import anyio

logger = logging.getLogger(__name__)

RETRY_SECONDS = 10


async def run_forever(job: Callable[[], Awaitable[None]]) -> None:
    """Run one job after another; a failed job is logged and the loop keeps going."""
    while True:
        try:
            await job()
        except Exception:
            logger.exception("job failed; next try in %s seconds", RETRY_SECONDS)
        await anyio.sleep(RETRY_SECONDS)
```

Cancellation still stops this loop, because anyio's cancellation error isn't an `Exception`.

`src/todo_api/tests/test_weather_client.py`, plain unit tests (no feature file, so no step comments):

```python
import httpx2
import pytest

from todo_api.weather.client import (
    CityNotFoundError,
    Forecast,
    WeatherClient,
    WeatherUnavailableError,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def client_replying(status: int, body: bytes) -> WeatherClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status, content=body, request=request)

    transport = httpx2.MockTransport(handler)
    return WeatherClient(httpx2.AsyncClient(transport=transport, base_url="https://weather.test"))


def client_that_cannot_connect() -> WeatherClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        msg = "connection refused"
        raise httpx2.ConnectError(msg, request=request)

    transport = httpx2.MockTransport(handler)
    return WeatherClient(httpx2.AsyncClient(transport=transport, base_url="https://weather.test"))


async def test_forecast_returns_the_parsed_reply() -> None:
    client = client_replying(200, b'{"city": "Oslo", "temperature_c": -3.5}')
    assert await client.forecast("Oslo") == Forecast(city="Oslo", temperature_c=-3.5)


async def test_forecast_raises_city_not_found_on_404() -> None:
    client = client_replying(404, b"")
    with pytest.raises(CityNotFoundError, match="city 'Atlantis' not found") as caught:
        await client.forecast("Atlantis")
    assert isinstance(caught.value.__cause__, httpx2.HTTPStatusError)


async def test_forecast_raises_unavailable_on_server_error() -> None:
    client = client_replying(500, b"")
    with pytest.raises(WeatherUnavailableError, match="status 500"):
        await client.forecast("Oslo")


async def test_forecast_raises_unavailable_when_it_cannot_connect() -> None:
    client = client_that_cannot_connect()
    with pytest.raises(WeatherUnavailableError, match="ConnectError"):
        await client.forecast("Oslo")


async def test_forecast_raises_unavailable_on_a_bad_reply() -> None:
    client = client_replying(200, b"not json")
    with pytest.raises(WeatherUnavailableError, match="unexpected reply"):
        await client.forecast("Oslo")
```

The `__init__.py` files in `src/todo_api/` and `src/todo_api/weather/` are empty.

## 12. Dos and don'ts

- ✅ Raise the most specific error, with the bad value in the message.
- ✅ Give the package one base error class, with one subclass per case a caller handles.
- ✅ Keep `try` blocks to the lines that can raise.
- ✅ Chain with `raise ... from error` when you translate an error.
- ✅ Catch `Exception` only at the edge, and log it there with `logger.exception`.
- ✅ Test each error with its exact class and `match=`.
- ❌ Don't write a bare `except:`, catch `BaseException`, or swallow an error with `pass`.
- ❌ Don't `raise Exception(...)` or use `assert` to check input.
- ❌ Don't log and re-raise at every layer, or put values in an f-string log message.
- ❌ Don't put secrets in error messages or logs.
- ❌ Don't import FastAPI into domain code, or raise `HTTPException` outside a router.
- ❌ Don't `return` from `finally`, or retry with `time.sleep`.

## 13. Checklist

- [ ] Every raise names a specific class, with a message that says what failed and with which value.
- [ ] Every custom error subclasses the package's base error and stores its data as attributes.
- [ ] Every `except` names exact classes; `except Exception` appears only at the edge and logs.
- [ ] Every translated error is chained with `from error`.
- [ ] Resources are closed by `with` or `async with`, not by hand in `except` blocks.
- [ ] Domain errors become `HTTPException` only in the router.
- [ ] No secrets in messages or logs; log calls use `%s` arguments.
- [ ] Every error path has a test with the exact class and `match=`.
- [ ] The full gate passes.

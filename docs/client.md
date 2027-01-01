# The client

## Closing what you open

A `Shazam` opens one connection pool on its first request and reuses it for every later one, so ten calls no longer cost ten connections. The pool lives until you close it, which `async with` does for you:

```python
async with Shazam() as shazam:
    ...
```

| Case | What happens |
|---|---|
| you never close it | the pool stays open and `aiohttp` warns `Unclosed client session` when the object is collected |
| no `async with` fits your code | `await shazam.close()` does the same job |
| a request after closing | `RuntimeError: Shazam is closed` |
| one `Shazam` across several `asyncio.run` calls | each new event loop opens a new pool and leaves the old one unclosed, with the same warning; use one `asyncio.run` around all the calls |
| a closed `Shazam` in a new event loop | still closed |

## Proxies, SOCKS and your own session

Every request goes through a transport, `AiohttpTransport()` unless you pass one. Give it your own `aiohttp.ClientSession` to route traffic your way; the transport never closes a session it was given:

```python
from aiohttp import ClientSession

from shazamio import AiohttpTransport, Shazam

async with (
    ClientSession(proxy="http://proxy.example.com:8080") as session,
    Shazam(transport=AiohttpTransport(session=session)) as shazam,
):
    out = await shazam.recognize("Gloria.ogg")
```

| You want | Do |
|---|---|
| an HTTP proxy | `ClientSession(proxy="http://...")`, as above |
| a SOCKS proxy | `ClientSession(connector=ProxyConnector.from_url("socks5://127.0.0.1:1080"))`, with `aiohttp-socks` |
| another HTTP library | a subclass of [`Transport`](api/transport.md#shazamio.transport.Transport), see below |

A session's `raise_for_status` is ignored, so every status still reaches the retries and the [errors](errors.md). The transport never closes a session you gave it.

A `Transport` subclass has two methods; `Shazam` does the rest, retries, status checks and parsing included:

| Method | Does |
|---|---|
| `send(request)` | sends a `Request` once and returns a `Response`, whatever its status; raises `TransportError` when no answer came |
| `close()` | frees what the transport holds |

A transport you pass stays yours to close, so one can serve several `Shazam` clients in turn.

## Retries

`Shazam(retry=...)` repeats a failed request, `Retry()` unless you pass your own. Its settings:

| Setting | Default | What it does |
|---|---|---|
| `attempts` | `5` | how many times a request goes out at most |
| `statuses` | `429` and every status from `500` up | which answers are sent again |
| `on_transport_error` | `False` | also send again a request that got no answer (`TransportError`); without it that error is raised at once |
| `start_delay` | `0.1` | the backoff starts here, so the first wait is 0.2 s |
| `factor` | `2.0` | each wait is this many times the last |
| `max_delay` | `60.0` | no wait is longer, a `Retry-After` included |

A `Retry-After` in seconds replaces the backoff. `retry=None` sends every request once, and each retry is logged at debug level on the `shazamio.retry` logger.

Three attempts on a `429` alone, and on a request that got no answer:

```python
from shazamio import Retry, Shazam

Shazam(
    retry=Retry(
        attempts=3,
        statuses=frozenset({429}),
        on_transport_error=True,
    ),
)
```

Anything else every request should pass through, a log line, a cache or a rate limit, is a `Transport` wrapping another one. The retries run outside it, so it sees every attempt:

```python
import time

from shazamio import AiohttpTransport, Request, Response, Shazam, Transport


class Timed(Transport):
    def __init__(self, inner: Transport) -> None:
        self._inner = inner

    async def send(self, request: Request) -> Response:
        started = time.monotonic()
        response = await self._inner.send(request)
        print(request.url, response.status, time.monotonic() - started)

        return response

    async def close(self) -> None:
        await self._inner.close()


Shazam(transport=Timed(AiohttpTransport()))
```

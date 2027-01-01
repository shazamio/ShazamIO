# Testing code that calls Shazam

`shazamio.transport.MockTransport` sends nothing: a function of yours answers every request, and the transport keeps each one in `requests`:

```python
from shazamio import Request, Response, Shazam
from shazamio.transport import MockTransport


def answer(request: Request) -> Response:
    return Response(
        status=429,
        content_type="text/html",
        text="",
    )


shazam = Shazam(
    transport=MockTransport(answer),
    retry=None,
)
```

The answers go through the same checks as the service's, so this one raises `RateLimited`; `retry=None` skips the waits the default retries would add.

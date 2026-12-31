# Errors

Every error the library raises about a request is a `ShazamError`:

| Error | Raised when |
|---|---|
| `BadResponse` | the service answered with another status or content type than the API answer; `.url`, the URL the client built, and `.status` say which |
| `RateLimited` | a `BadResponse` for a throttled request, status `429`, still there after the [retries](client.md#retries); back off |
| `BadPayload` | the answer arrived and fits no model |
| `NotFound` | a country, city, Apple id or track the service does not know, the empty `204` of an unknown track key included; also a `LookupError`. The video endpoint's `204` is no error: `get_youtube_data` returns `None`, since it answers `204` for tracks that do have a video |
| `TransportError` | no answer came: a failed connection or proxy, a timeout; the transport's own error is its `__cause__` |

A wrong argument raises `ValueError` or `TypeError` before any request is sent, and a request on a closed `Shazam` raises `RuntimeError`. `SignatureError` comes from [`recognize`](recognize.md) alone.

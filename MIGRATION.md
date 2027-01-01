# Upgrading from 0.9 to 0.10

0.10 rebuilds the package around one `Shazam` client and breaks the API on
purpose: there are no old names kept for a transition. Most code needs four
kinds of edits, shown below in code, and the table at the end lists every
change one by one.

## One client, one chart method

The four public objects of 0.9 (`Shazam`, `HTTPClient`, `GeoService`,
`Serialize`) are one `Shazam` now, and the five chart methods are one
`top_tracks`. `async with` closes the client; without it, call
`await shazam.close()`.

```python
import asyncio

from shazamio import GenreMusic, Shazam


async def main() -> None:
    # 0.9: `Shazam(endpoint_country="GB")`
    async with Shazam(country="GB") as shazam:
        # 0.9: `await shazam.top_world_tracks(limit=10)`
        world = (await shazam.top_tracks())[:10]

        # 0.9: `await shazam.top_city_tracks("GB", city_name="London")`
        london = await shazam.top_tracks("GB", city="London")

        # 0.9: `await shazam.top_world_genre_tracks(GenreMusic.POP)`
        pop = await shazam.top_tracks(genre=GenreMusic.POP)

        print(world[0].title, london[0].title, pop[0].title)


asyncio.run(main())
```

## Models instead of dictionaries

Every track method returns a model, so `out["track"]["title"]` becomes
`out.track.title`, and `Serialize` is gone.

Not every key carries over. Top-level keys stay as attributes or in
`model_extra`, but the `images`, `hub` and `artists` objects keep only the
values the model reads (`photo_url`, `apple_music_url`, `ringtone`,
`providers`, `artist_id`), so `out.track.images.background` raises
`AttributeError`. [What the track methods return](https://shazamio.github.io/ShazamIO/tracks/#what-the-track-methods-return)
says which values those are.

```python
import asyncio

from shazamio import Shazam


async def main() -> None:
    async with Shazam() as shazam:
        # 0.9: `out = await shazam.recognize("Gloria.ogg")`
        #      `title = Serialize.full_track(out).track.title`
        out = await shazam.recognize("Gloria.ogg")

        if out.track is not None:
            print(out.track.title)

        # 0.9: `about = await shazam.track_about(track_id=552406075)`
        #      `print(Serialize.track(about).title)`
        about = await shazam.track_about(552406075)

        print(about.title, about.subtitle)


asyncio.run(main())
```

## One family of errors

Every error about a request is a `ShazamError`, so one `except` catches all of
them, and the narrower classes say what happened.

```python
import asyncio

from shazamio import NotFound, RateLimited, Shazam, ShazamError


async def main() -> None:
    async with Shazam() as shazam:
        try:
            about = await shazam.track_about(552406075)
        # 0.9: `except FailedDecodeJson`, raised for an unknown track key
        except NotFound:
            print("no such track")
        except RateLimited:
            print("Shazam asks to slow down")
        # 0.9: one `except` per class, with no common parent
        except ShazamError as er:
            print("the request failed:", er)
        else:
            print(about.title)


asyncio.run(main())
```

## Proxies and retries

A proxy lives on a session of yours, not on every call, and the retry options
are one `Retry`. Five attempts are the default now, against 20 in 0.9.

```python
import asyncio

from aiohttp import ClientSession

from shazamio import AiohttpTransport, Retry, Shazam


async def main() -> None:
    # 0.9: `await shazam.recognize("Gloria.ogg", proxy="http://proxy.example.com:8080")`
    #      `Shazam(http_client=HTTPClient(retry_options=ExponentialRetry(attempts=20)))`
    async with (
        ClientSession(proxy="http://proxy.example.com:8080") as session,
        Shazam(
            transport=AiohttpTransport(session=session),
            retry=Retry(attempts=20),
        ) as shazam,
    ):
        out = await shazam.recognize("Gloria.ogg")

        print(out.matches)


asyncio.run(main())
```

## Every change

| 0.9 | 0.10 |
|---|---|
| `top_world_tracks()`, `top_country_tracks(country_code)`, `top_city_tracks(country_code, city_name=...)`, `top_world_genre_tracks(genre)`, `top_country_genre_tracks(country_code, genre=...)` | `top_tracks()`, `top_tracks(country_code)`, `top_tracks(country_code, city=...)`, `top_tracks(genre=...)`, `top_tracks(country_code, genre=...)` |
| `limit=` and `offset=` on the chart methods | slice the list: `tracks[offset:offset + limit]` |
| methods returning `dict` | `ResponseTrack`, `TrackInfo`, `YoutubeData` models; `get_youtube_data` still returns `None` when the service answers an empty `204`, now in its return type: check `if video is None` before reading it |
| `Serialize.track(payload)`, `Serialize.full_track(payload)`, `Serialize.youtube(payload)` | `TrackInfo.model_validate(payload)`, `ResponseTrack.model_validate(payload)`, `YoutubeData.model_validate(payload)` |
| `proxy=` on every method, positional in `recognize(data, proxy)` and `track_about(track_id, proxy)` | a session of yours: `ClientSession(proxy=...)` passed as `Shazam(transport=AiohttpTransport(session=...))`, closed by you |
| a subclass of `HTTPClientInterface`, for SOCKS or anything else | `AiohttpTransport(session=...)` on the connector you need, or a `Transport` subclass for another HTTP library |
| `Shazam(http_client=HTTPClient(retry_options=ExponentialRetry(...)))` | `Shazam(retry=Retry(...))`, whose `start_delay` and `max_delay` are `start_timeout` and `max_timeout`; `statuses` is now the whole set retried, so `statuses=S` with the default `retry_all_server_errors=True` becomes `statuses=frozenset(S) \| set(range(500, 1000))`; `exceptions=` becomes `on_transport_error=True`, which retries every `TransportError`; `evaluate_response_callback=` and the other retry classes become a `Transport` of yours wrapping `AiohttpTransport` |
| 20 attempts by default, as `ExponentialRetry(attempts=20)` | 5 attempts, about 3 s of backoff without `Retry-After`; `Shazam(retry=Retry(attempts=20))` restores the old patience |
| `aiohttp.ClientError` or `TimeoutError` from a call | `TransportError`, the original as its `__cause__` |
| `Shazam(endpoint_country="GB")` | `Shazam(country="GB")`, every argument by keyword |
| `Shazam(segment_duration_seconds=n)` | `recognize(..., options=SearchParams(segment_duration_seconds=n))` |
| `recognize(data, proxy, options)`, `options` positional | `recognize(data, options=...)`, `options` and `max_skew` by keyword |
| `send_recognize_request_v2(sig)`, also `sig=...` | `recognize_signature(signature)`, the keyword is `signature=` |
| `shazamio.schemas.models`, `shazamio.schemas.charts` | `shazamio` or `shazamio.models` |
| `FailedDecodeJson` from `track_about` for an unknown track key | `NotFound` |
| `FailedDecodeJson` anywhere else, such as an HTML page | `BadResponse` |
| `BadParseData` | `BadPayload` |
| `BadResponseStatus`, `BadContentType` | `BadResponse` |
| `BadCityName`, `BadCountryName`, `BadAppleIds` for an id the service does not know | `NotFound` |
| `BadAppleIds` for an empty id list | `ValueError`, before any request |
| `ValueError` for `recognize` data that is neither a path nor bytes | `TypeError` |
| `GeoService`, `HTTPClient`, `Serialize`, `CountryCode`, and `BadMethod`, which only an HTTP verb other than GET or POST raised | gone |
| `shazamio.api`, `shazamio.misc`, `shazamio.schemas` and the other submodules | `shazamio` itself, or one of `shazamio.client`, `shazamio.enums`, `shazamio.exceptions`, `shazamio.models`, `shazamio.retry`, `shazamio.transport` |
| the attributes `headers()`, `language`, `endpoint_country`, `http_client`, `geo_service`, `core_recognizer` | gone, the constructor arguments are not exposed |
| a debug record per attempt on the `shazamio.request` logger | a debug record per retry on the `shazamio.retry` logger |
| Python 3.10, `aiohttp>=3.8.0`, `aiohttp-retry>=2.3` | Python 3.11, `aiohttp>=3.11`, no `aiohttp-retry` |
| `GenreMusic` as a plain `Enum` | a `StrEnum`: `f"{GenreMusic.ROCK}"` is `rock` |

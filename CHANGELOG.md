# Changelog

Releases before 0.10.0 are described on the
[GitHub releases page](https://github.com/shazamio/ShazamIO/releases).

## 0.10.0 (unreleased)

This release breaks the API. [The upgrade guide](https://shazamio.github.io/ShazamIO/migration/) shows the move in
code and lists every change.

### Changed

- One `Shazam` client replaces `Shazam`, `HTTPClient`, `GeoService` and
  `Serialize`.
- One `top_tracks(country_code, city=..., genre=...)` replaces the five chart
  methods.
- `recognize`, `track_about`, `search_tracks_via_itunes` and
  `get_youtube_data` return a model (`ResponseTrack`, `TrackInfo`,
  `YoutubeData`) instead of a `dict`, as the chart methods already did.
- Every error about a request is a `ShazamError`: `BadResponse`,
  `RateLimited`, `BadPayload`, `NotFound` and `TransportError`. An unknown track
  key raises `NotFound`.
- Retries try 5 times by default instead of 20 and follow `Retry-After`;
  `Shazam(retry=Retry(...))` sets them.
- A proxy is set on a session of your own, passed as
  `Shazam(transport=AiohttpTransport(session=...))`, instead of on every call.
- Every constructor argument is passed by keyword, and `endpoint_country` is
  `country`.
- `GenreMusic` is a `StrEnum`.
- Python 3.11 and `aiohttp>=3.11` are the minimum.

### Added

- `Transport`, to send requests through another HTTP library or to wrap every
  request, and `MockTransport`, to test code that calls Shazam without the
  network, both in `shazamio.transport`.
- `Shazam(recognition_device=Device.ANDROID)` recognizes as an Android device
  instead of an iPhone.

### Removed

- `limit=` and `offset=` on the chart methods, which only sliced the full list.
- The dependency on `aiohttp-retry`.
- The submodules `shazamio.api`, `shazamio.misc`, `shazamio.schemas` and the
  other ones 0.10 does not ship; the modules left are `shazamio.client`,
  `shazamio.enums`, `shazamio.exceptions`, `shazamio.models`, `shazamio.retry`
  and `shazamio.transport`.

### Fixed

- A city chart fetches the list of cities once instead of twice.
- A chart row whose field count differs from the header is skipped instead of
  failing the whole chart.
- `search_tracks_via_itunes` no longer fails as a whole when Shazam has no
  track under one of the keys it maps.
- The default retry backoff of one request drops from about 12 minutes to about
  3 seconds, not counting the requests themselves or a `Retry-After` the service
  sends.

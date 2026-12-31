# Tracks

## About a track

Read a track by its Shazam key, the number in its page's URL: <https://www.shazam.com/track/552406075/ale-jazz>.

```python
import asyncio
from shazamio import Shazam


async def main():
    async with Shazam() as shazam:
        track = await shazam.track_about(552406075)

        print(track.title, track.subtitle)


asyncio.run(main())
```

## YouTube video of a track

The video Shazam shows for a track, looked up by its artist and title. The endpoint goes through spells of answering an empty `204` for every track, songs with a video included, and the call then returns `None`.

```python
import asyncio
from shazamio import Shazam


async def main():
    async with Shazam() as shazam:
        out = await shazam.recognize("Gloria.ogg")

        video = await shazam.get_youtube_data(out.track.youtube_link)
        if video is None:
            print("no video this time")
        else:
            print(video.uri)  # https://youtu.be/6dYWe1c3OyU?autoplay=1


asyncio.run(main())
```

## Apple Music ids to Shazam track keys

Resolve Apple Music track ids to the Shazam track keys `track_about` takes, in one request. A call with several ids keys every entry by the id Shazam stores, which can be one you never sent, so read the values instead of indexing by what you asked for. A call with a single id keys it by that id. Either way an id Shazam has no track for is absent, so the map can be shorter than the list you passed.

```python
import asyncio
from shazamio import Shazam


async def main():
    async with Shazam() as shazam:
        keys = await shazam.track_keys_from_apple_ids([1125281672, 1440650711])

        print(keys)  # {'1125281672': '325127876', '6781023657': '56670613'}


asyncio.run(main())
```

## Search tracks by text, through Apple's index

Shazam no longer answers text search, so this searches Apple's iTunes index and fetches the Shazam track of every song found. Relevance and order are Apple's. Songs Shazam has no track for are left out and versions sharing one Shazam track come back once, so you can get fewer tracks than `limit`. Each song costs two requests, which is why `limit` defaults to 5.

```python
import asyncio
from shazamio import Shazam


async def main():
    async with Shazam() as shazam:
        tracks = await shazam.search_tracks_via_itunes("daft punk one more time")

        print([track.title for track in tracks])
        # ['One More Time', 'One More Time (12 Mix)', "One More Time (Romanthony's Unplugged)"]


asyncio.run(main())
```

## What the track methods return

| Method | Returns | When Shazam has nothing |
|---|---|---|
| `recognize` | [`ResponseTrack`](#responsetrack) | `.track` is `None` and `.matches` is empty |
| `track_about` | [`TrackInfo`](#trackinfo) | raises `NotFound` |
| `search_tracks_via_itunes` | a list of [`TrackInfo`](#trackinfo) | fewer tracks, or none |
| `get_youtube_data` | [`YoutubeData`](#youtubedata), or `None` | `None` |
| `track_keys_from_apple_ids` | a `dict`: Apple id to Shazam key, both `str` | that id is missing from the `dict` |

An answer that does not fit the model raises `BadPayload`. Charts have [their own model](charts.md#what-a-chart-entry-holds).

The examples below come from recognizing `Gloria.ogg`, the file the README uses.

### `ResponseTrack`

What `recognize` returns.

| Field | Type | What it is | Example |
|---|---|---|---|
| `track` | `TrackInfo` or `None` | the song found; `None` when nothing matched | the [`TrackInfo`](#trackinfo) below |
| `matches` | list of `MatchModel` | every match; empty when nothing matched | 10 matches; the example below is the first |
| `tag_id` | `UUID` or `None` | the id of this recognition | `e3c8c9fb-b0f0-49d5-a39b-0146aba90bcf` |
| `retry_ms` | `int` or `None` | how long Shazam asks you to wait before the next try | `None` |
| `location` | `LocationModel` or `None` | its one field is `accuracy` | `accuracy=0.01` |
| `timestamp` | `int` or `None` | the timestamp the request sent, echoed back | `428211189` |
| `timezone` | `str` or `None` | the time zone the request sent, echoed back | `"Europe/Paris"` |

Each `MatchModel` in `matches`:

| Field | Type | What it is | Example |
|---|---|---|---|
| `id` | `str` | Shazam's id of the match, not the track key | `"211404070"` |
| `offset` | `float` | where in the song your audio starts, in seconds | `92.9` |
| `time_skew` | `float` | how much faster or slower your audio plays; near `0` for a real match | `0.0000468` |
| `frequency_skew` | `float` | how much higher or lower it sounds; near `0` for a real match | `-0.000161` |
| `channel` | `str` or `None` | which channel matched, when Shazam says | `None` |

### `TrackInfo`

One track, from `track_about`, `search_tracks_via_itunes` or `ResponseTrack.track`.

| Field | Type | What it is | Example |
|---|---|---|---|
| `key` | `int` | the Shazam track key, what `track_about` takes | `53982678` |
| `title` | `str` | the song title | `"I Will Survive"` |
| `subtitle` | `str` | the artist | `"Gloria Gaynor"` |
| `artist_id` | `str` or `None` | the artist's Apple Music id | `"136869"` |
| `photo_url` | `str` or `None` | the cover art, 400 by 400 | `"https://is1-ssl.mzstatic.com/.../400x400cc.jpg"` |
| `shazam_url` | `str`, never `None` | the track's page on shazam.com | `"https://www.shazam.com/track/53982678"` |
| `apple_music_url` | `str` or `None` | the album page on Apple Music; the `?i=` query that points at the track is dropped | `"https://music.apple.com/gb/album/i-will-survive/1475006468"` |
| `spotify_uri` | `str` or `None` | a Spotify search for the track | `"spotify:search:I%20Will%20Survive%20Gloria%20Gaynor"` |
| `spotify_uri_query` | `str` or `None` | just the search words of `spotify_uri` | `"I%20Will%20Survive%20Gloria%20Gaynor"` |
| `youtube_link` | `str`, never `None` | the URL `get_youtube_data` takes | `"https://cdn.shazam.com/video/v3/-/GB/iphone/53982678/youtube/video?q=..."` |
| `ringtone` | `str` or `None` | despite the name, a short audio preview of the track | `"https://audio-ssl.itunes.apple.com/.../mzaf_12388805681805224989.plus.aac.ep.m4a"` |
| `providers` | list of `HubProvider` | other services with the track, each a `caption`, a `type` and its `actions` (links) | `Open in Spotify`, `Open in Deezer` |
| `sections` | list of sections, or `None` | the tabs of the track page: song details, lyrics, video, artist, related tracks | `SongSection`, `RelatedSection` |

Other top-level keys Shazam sends stay on the model too:

| To read | Write | Example |
|---|---|---|
| one key | `track.genres` | `{"primary": "Pop"}` |
| one key | `track.isrc` | `"USUR10200634"` |
| all of them | `track.model_extra` | a `dict` of every such key |

The nested `images`, `hub` and `artists` objects are not kept: only the values the fields above take from them survive, so `images.background` or `hub.explicit` is gone.

### `YoutubeData`

What `get_youtube_data` returns.

| Field | Type | What it is |
|---|---|---|
| `uri` | `str` or `None` | the video link, `https://youtu.be/...` |
| `caption` | `str` | the video title |
| `image` | `YoutubeImage` | the thumbnail: its `url` and `dimensions` (`width`, `height`) |
| `actions` | list of `HubProviderAction` | the links Shazam offers; `uri` is the first one's |

## Where everything else lives

| You want | Write |
|---|---|
| a model from a JSON answer you saved | `TrackInfo.model_validate(payload)` |
| the client, `Retry`, the transports, the errors, the enums, and `ResponseTrack`, `TrackInfo`, `YoutubeData`, `ChartTrack` | `from shazamio import ...` |
| a nested model (`MatchModel`, `HubProvider`, `SongSection` and the rest) | `from shazamio.models import ...` |
| `MockTransport` and its `Handler` | `from shazamio.transport import ...` |
| `send_with_retry` | `from shazamio.retry import ...` |
| `WINDOW_SECONDS` | `from shazamio.client import ...` |

The [API reference](api/models.md) lists every field of every model.

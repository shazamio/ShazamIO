# Charts

One method, `top_tracks`, reads every chart Shazam publishes:

| Call | Chart |
|---|---|
| `top_tracks()` | the 200 most shazamed tracks worldwide, as on <https://www.shazam.com/charts/top-200/world> |
| `top_tracks("NL")` | one country, by its two-letter code |
| `top_tracks("RU", city="Moscow")` | one city, named as `services/charts/locations` publishes it |
| `top_tracks(genre=GenreMusic.ROCK)` | one genre worldwide |
| `top_tracks("ES", genre=GenreMusic.HIP_HOP_RAP)` | one genre in one country |

| Mistake | What happens |
|---|---|
| a city without a country, a city with a genre, an unknown genre | `ValueError`, before any request |
| a country or city with no chart | `NotFound` |
| a genre Shazam does not offer in that country (it offers a handful per country) | `BadResponse` with status `404` |

```python
import asyncio
from shazamio import GenreMusic, Shazam


async def main():
    async with Shazam() as shazam:
        world = await shazam.top_tracks()
        dutch = await shazam.top_tracks("NL")
        moscow = await shazam.top_tracks("RU", city="Moscow")
        rock = await shazam.top_tracks(genre=GenreMusic.ROCK)
        spanish_rap = await shazam.top_tracks("ES", genre=GenreMusic.HIP_HOP_RAP)

        for track in world[:10]:
            print(f"{track.rank}. {track.artist} - {track.title}")


asyncio.run(main())
```

## What a chart entry holds

`top_tracks` returns a list of `ChartTrack`:

| Field | Type | What it is |
|---|---|---|
| `rank` | `int` | the place in the chart, from 1 |
| `artist` | `str` | the artist |
| `title` | `str` | the song title |

That is all: Shazam publishes charts as CSV with these three columns, so a chart entry has no track key, no artwork and no links, and nothing in the library can look its track up (Shazam retired the search that did).

| Case | What happens |
|---|---|
| a broken row (not three columns, or a rank that is no number) | skipped, with a warning on the `shazamio._parsers` logger, so the list can be shorter than Shazam's |
| only part of a chart | Shazam always sends the whole one: slice the list, `tracks[10:20]` |

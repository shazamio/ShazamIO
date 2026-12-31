<p align="center">
<a href="https://pypi.org/project/shazamio/"><img src="https://badge.fury.io/py/shazamio.svg" alt="PyPI version"></a>
<a href="https://pepy.tech/projects/shazamio"><img src="https://pepy.tech/badge/shazamio" alt="Downloads"></a>
<a href="https://pepy.tech/projects/shazamio"><img src="https://pepy.tech/badge/shazamio/month" alt="Downloads per month"></a>
<a href="https://github.com/shazamio/ShazamIO/blob/master/LICENSE.txt"><img src="https://img.shields.io/github/license/shazamio/ShazamIO.svg" alt="License"></a>
<br><br>

  <img width="1000" src="https://user-images.githubusercontent.com/64792903/109359596-ca561a00-7896-11eb-9c93-9cf1f283b1a5.png">
</p>

<!-- --8<-- [start:intro] -->
A free asynchronous Python 3.11+ client for the reverse engineered Shazam API, built on asyncio and aiohttp. It recognizes a song from a file or from bytes, reads a track, and returns every chart Shazam publishes.

```
pip install shazamio
```

<!-- --8<-- [start:example] -->
`Gloria.ogg` ships with the repository, in `examples/data/`.

```python
import asyncio
from shazamio import Shazam


async def main():
    async with Shazam() as shazam:
        out = await shazam.recognize("Gloria.ogg")

        print(out.track.title)  # I Will Survive


asyncio.run(main())
```
<!-- --8<-- [end:example] -->
<!-- --8<-- [end:intro] -->

## Documentation

**https://shazamio.github.io/ShazamIO/** covers recognition, tracks, charts, proxies, retries, errors, testing, and the API reference.

## Upgrading from 0.9

0.10 rebuilds the package around one `Shazam` client and breaks the API.
[The upgrade guide](https://shazamio.github.io/ShazamIO/migration/) shows the move in code and lists every change.

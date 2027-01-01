import asyncio
from pathlib import Path
from typing import Final

from shazamio import Shazam

# Resolved from this file, so the example runs from any directory.
SAMPLE: Final[Path] = Path(__file__).parent / "data" / "Gloria.ogg"


async def main() -> None:
    async with Shazam() as shazam:
        out = await shazam.recognize(SAMPLE)
        if out.track is None:
            return

        # The endpoint goes through spells of answering an empty `204` for every
        #  track, songs with a video included, and the call then returns `None`.
        video = await shazam.get_youtube_data(link=out.track.youtube_link)
        if video is None:
            print("no video this time")
        else:
            print(video.uri)  # https://youtu.be/6dYWe1c3OyU?autoplay=1


asyncio.run(main())

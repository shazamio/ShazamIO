# Recognize a song

| `recognize` takes | Example |
|---|---|
| a file path | `"Gloria.ogg"` |
| a `pathlib.Path` | `Path("Gloria.ogg")` |
| the bytes of an audio file | `Path("Gloria.ogg").read_bytes()` |

--8<-- "README.md:example"

| Case | What happens |
|---|---|
| a song is found | a [`ResponseTrack`](tracks.md#responsetrack) whose `.track` is the song |
| nothing matched | a `ResponseTrack` whose `.track` is `None` |
| the audio cannot be read, a missing file included | `SignatureError` |

The signature covers 12 s of the audio, the window Shazam clients send. `options=SearchParams(segment_duration_seconds=...)` takes another one and warns, and from 15 s up Shazam finds nothing at all.

## When a match may be wrong

Shazam sometimes answers with a confident match for the wrong track, and some recordings get one at every offset. `recognize(..., max_skew=1e-3)` turns an answer whose first match is skewed beyond the limit into a no-match, which removes most of those. It is off by default because it also rejects audio played faster, slower or pitch-shifted; the [`recognize`](api/client.md#shazamio.client.Shazam.recognize) docstring has the measurements.

## Recognition request profiles

Recognition defaults to the iPhone route, as in 0.9.0. To diagnose differences between client profiles, select a fixed route explicitly:

```python
from shazamio import Device, Shazam

async with Shazam(recognition_device=Device.ANDROID) as shazam:
    result = await shazam.recognize("audio.wav")
```

| `recognition_device` | What changes |
|---|---|
| `Device.IPHONE` | nothing: the default |
| `Device.ANDROID` | the device part of the recognition URL; Apple Music links may come as `intent://` |
| `Device.WEB` | the device part of the recognition URL; `hub.providers` may be missing |

| Case | What happens |
|---|---|
| plain strings | `"iphone"`, `"android"` and `"web"` work too; the enum is for type checking |
| a wrong value | `ValueError` when the client is built |
| headers | every profile keeps `X-Shazam-Platform: IPHONE`, `X-Shazam-AppVersion: 14.1.0` and a random Android Dalvik user agent |
| other endpoints | keep their routes and headers |
| what it never changes | fingerprints, retries, rate limits; profiles never rotate by themselves, and a `429` still means back off |

Code reading `providers` or the Apple Music link should keep the default until it has checked the other profiles.

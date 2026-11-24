import json
from http import HTTPMethod, HTTPStatus
from typing import Final

import pytest

from scripts.probe_endpoints import (
    Call,
    Exchange,
    Outcome,
    Probe,
    Verdict,
    classify,
    probes,
    run_probe,
    unprobed_methods,
)
from shazamio import (
    BadResponse,
    NotFound,
    RateLimited,
    Request,
    Response,
    ResponseTrack,
    Shazam,
    ShazamError,
    TrackInfo,
)
from shazamio.transport import MockTransport

_NO_MATCH: Final[ResponseTrack] = ResponseTrack.model_validate(
    {
        "tagid": "11111111-1111-7111-8111-111111111111",
        "matches": [],
    },
)

_CHART: Final[Probe] = Probe(
    method=Shazam.top_tracks.__name__,
    label="top_tracks()",
    call=Shazam.top_tracks,
)

_UNOFFERED_GENRE: Final[Probe] = Probe(
    method=Shazam.top_tracks.__name__,
    label="top_tracks('RU', genre=rock)",
    call=Shazam.top_tracks,
    expected=Verdict.BAD_INPUT,
)

_REQUEST: Final[Request] = Request(
    method=HTTPMethod.GET,
    url="https://example.com/chart",
)


def _answered(
    *,
    status: int,
    content_type: str,
    text: str,
    error: ShazamError | None = None,
) -> Outcome:
    response = Response(
        status=status,
        content_type=content_type,
        text=text,
    )

    exchange = Exchange(
        request=_REQUEST,
        response=response,
    )

    return Outcome(
        exchanges=[exchange],
        error=error,
    )


_CSV: Final[Outcome] = _answered(
    status=200,
    content_type="text/csv",
    text="1,Artist,Title",
)

_WEBSITE: Final[Outcome] = _answered(
    status=200,
    content_type="text/html",
    text="<!doctype html>",
    error=BadResponse(
        "answered text/html",
        url="https://example.com/chart",
        status=200,
    ),
)

_CLEAN_MISS: Final[Outcome] = _answered(
    status=404,
    content_type="application/octet-stream",
    text="",
    error=BadResponse(
        "answered 404",
        url="https://example.com/chart",
        status=404,
    ),
)

_NO_CONTENT: Final[Outcome] = _answered(
    status=204,
    content_type="application/octet-stream",
    text="",
    error=BadResponse(
        "answered 204",
        url="https://example.com/chart",
        status=204,
    ),
)

_THROTTLED: Final[Outcome] = _answered(
    status=429,
    content_type="text/html",
    text="<html>Too Many Requests</html>",
    error=RateLimited(
        "answered 429",
        url="https://amp.shazam.com/tag",
        status=429,
    ),
)


def test_every_public_method_has_a_probe() -> None:
    assert unprobed_methods(probes()) == set()


@pytest.mark.parametrize(
    ("probe", "outcome", "expected"),
    [
        pytest.param(_CHART, _CSV, Verdict.LIVE, id="live"),
        pytest.param(_CHART, _WEBSITE, Verdict.DEAD, id="website-shell"),
        pytest.param(_UNOFFERED_GENRE, _WEBSITE, Verdict.DEAD, id="website-shell-on-bad-input"),
        pytest.param(_UNOFFERED_GENRE, _CLEAN_MISS, Verdict.BAD_INPUT, id="clean-miss"),
        pytest.param(_UNOFFERED_GENRE, _CSV, Verdict.UNEXPECTED, id="bad-input-answered"),
        pytest.param(_CHART, _NO_CONTENT, Verdict.UNEXPECTED, id="no-content"),
        pytest.param(_CHART, _THROTTLED, Verdict.UNEXPECTED, id="throttled"),
        pytest.param(
            _CHART,
            Outcome(
                exchanges=[],
                error=NotFound("no request sent"),
            ),
            Verdict.UNEXPECTED,
            id="raised-before-sending",
        ),
    ],
)
def test_classify(
    probe: Probe,
    *,
    outcome: Outcome,
    expected: Verdict,
) -> None:
    assert classify(probe, outcome=outcome) is expected


# `get_youtube_data` answers `None` on the empty `204`, which the probe has to
#  raise, or it reports the video endpoint live while it gave nothing.
@pytest.mark.asyncio
async def test_the_video_probe_raises_on_an_empty_204() -> None:
    def answer(request: Request) -> Response:
        if "/video/" in request.url:
            return Response(
                status=HTTPStatus.NO_CONTENT,
                content_type="application/json",
                text="",
            )

        track = {"key": "549952578", "title": "I Will Survive", "subtitle": "Gloria Gaynor"}
        return Response(
            status=HTTPStatus.OK,
            content_type="application/json",
            text=json.dumps(track),
        )

    (video_probe,) = (
        probe for probe in probes() if probe.method == Shazam.get_youtube_data.__name__
    )

    shazam = Shazam(
        transport=MockTransport(answer),
        retry=None,
    )

    with pytest.raises(ShazamError, match="answered 204, no video"):
        await video_probe.call(shazam)


def _answer_nothing(_request: Request) -> Response:
    raise AssertionError


async def _no_tracks(_shazam: Shazam, /) -> list[TrackInfo]:
    return []


async def _no_match(_shazam: Shazam, /) -> ResponseTrack:
    return _NO_MATCH


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(_no_tracks, id="empty-list"),
        pytest.param(_no_match, id="recognition-without-match"),
    ],
)
@pytest.mark.asyncio
async def test_a_probe_that_returns_nothing_is_unexpected(
    call: Call,
) -> None:
    probe = Probe(
        method=Shazam.search_tracks_via_itunes.__name__,
        label="probe()",
        call=call,
    )

    # The probe sends nothing, so any handler does.
    outcome = await run_probe(probe, transport=MockTransport(_answer_nothing))

    assert classify(probe, outcome=outcome) is Verdict.UNEXPECTED

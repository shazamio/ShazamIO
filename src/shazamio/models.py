from typing import Annotated, Any, Final, Literal, TypeAlias
from urllib.parse import quote_plus, urlencode, urlparse, urlunparse
from uuid import UUID

from pydantic import AliasPath, BaseModel, ConfigDict, Field

from shazamio._urls import YOUTUBE_VIDEO_URL

__all__ = [
    "ActionModel",
    "ArtistSection",
    "BaseIdTypeModel",
    "BeaconDataLyricsSection",
    "ChartTrack",
    "HubProvider",
    "HubProviderAction",
    "LocationModel",
    "LyricsSection",
    "MatchModel",
    "RelatedSection",
    "ResponseTrack",
    "ShareModel",
    "SongMetaPages",
    "SongMetadata",
    "SongSection",
    "TopTracksModel",
    "TrackInfo",
    "TrackSectionType",
    "VideoSection",
    "YoutubeData",
    "YoutubeDimensions",
    "YoutubeImage",
]


_SPOTIFY: Final[str] = "SPOTIFY"
_SPOTIFY_SEARCH: Final[str] = "spotify:search:"


class ChartTrack(BaseModel):
    """One row of a chart. Three columns is everything Shazam publishes."""

    rank: int
    artist: str
    title: str


class ShareModel(BaseModel):
    subject: str
    text: str
    href: str
    image: str
    twitter: str
    html: str
    snapchat: str


class ActionModel(BaseModel):
    name: str
    type: str
    share: ShareModel
    uri: str


class SongMetaPages(BaseModel):
    image: str
    caption: str


class SongMetadata(BaseModel):
    title: str
    text: str


class SongSection(BaseModel):
    type: Literal["SONG"]
    meta_pages: list[SongMetaPages] = Field(validation_alias="metapages")
    tab_name: str = Field(validation_alias="tabname")
    metadata: list[SongMetadata]


class BaseIdTypeModel(BaseModel):
    type: str
    id: str


class TopTracksModel(BaseModel):
    url: str


class ArtistSection(BaseModel):
    type: Literal["ARTIST"]
    id: str
    name: str
    verified: bool
    actions: list[BaseIdTypeModel]
    tab_name: str = Field(validation_alias="tabname")
    top_tracks: TopTracksModel = Field(validation_alias="toptracks")


# Optional so a partial `beacondata` payload cannot fail the whole track load.
class BeaconDataLyricsSection(BaseModel):
    lyrics_id: str | None = Field(default=None, validation_alias="lyricsid")
    provider_name: str | None = Field(default=None, validation_alias="providername")
    common_track_id: str | None = Field(default=None, validation_alias="commontrackid")


class LyricsSection(BaseModel):
    type: Literal["LYRICS"]
    text: list[str]
    footer: str
    tab_name: str = Field(validation_alias="tabname")
    beacon_data: BeaconDataLyricsSection | None = Field(validation_alias="beacondata")


class VideoSection(BaseModel):
    tab_name: str = Field(validation_alias="tabname")
    youtube_url: str = Field(validation_alias="youtubeurl")
    type: Literal["VIDEO"] = "VIDEO"


class HubProviderAction(BaseModel):
    name: str
    type: str
    uri: str


class HubProvider(BaseModel):
    caption: str
    type: str
    actions: list[HubProviderAction]


class YoutubeDimensions(BaseModel):
    width: int
    height: int


class YoutubeImage(BaseModel):
    dimensions: YoutubeDimensions
    url: str


class YoutubeData(BaseModel):
    model_config = ConfigDict(extra="allow")

    caption: str
    image: YoutubeImage
    actions: list[HubProviderAction]
    uri: str | None = None

    def model_post_init(self, _context: Any, /) -> None:
        self.uri = self.actions[0].uri if self.actions else None


class RelatedSection(BaseModel):
    type: Literal["RELATED"]
    url: str
    tab_name: str = Field(validation_alias="tabname")


TrackSectionType: TypeAlias = Annotated[
    SongSection | VideoSection | LyricsSection | RelatedSection | ArtistSection,
    Field(discriminator="type"),
]


class MatchModel(BaseModel):
    id: str
    offset: float
    time_skew: float = Field(validation_alias="timeskew")
    frequency_skew: float = Field(validation_alias="frequencyskew")
    channel: str | None = None


class LocationModel(BaseModel):
    accuracy: float


class TrackInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    key: int
    title: str
    subtitle: str
    # `artists[0].id` is the literal `42` on every payload Shazam serves, so the
    #  Apple id beside it is the only one that identifies the artist.
    artist_id: str | None = Field(
        default=None,
        validation_alias=AliasPath("artists", 0, "adamid"),
    )
    shazam_url: str | None = None
    photo_url: str | None = Field(
        default=None,
        validation_alias=AliasPath("images", "coverarthq"),
    )
    spotify_uri_query: str | None = None
    apple_music_url: str | None = Field(
        default=None,
        validation_alias=AliasPath("hub", "options", 0, "actions", 0, "uri"),
    )
    ringtone: str | None = Field(
        default=None,
        validation_alias=AliasPath("hub", "actions", 1, "uri"),
    )
    providers: list[HubProvider] = Field(
        default_factory=list,
        validation_alias=AliasPath("hub", "providers"),
    )
    spotify_uri: str | None = None
    youtube_link: str | None = None
    sections: list[TrackSectionType] | None = Field(default_factory=list)

    def model_post_init(self, _context: Any, /) -> None:
        # Behind the Shazam headers `/track/{key}` answers `307` to
        #  `/song/{appleId}/{slug}`, and `404` for a key with no track, so the key
        #  is what makes this resolve. It used to be built from `artist_id`.
        self.shazam_url = f"https://www.shazam.com/track/{self.key}"
        self.apple_music_url = self.__apple_music_url()
        self.spotify_uri = self.__spotify_uri()
        self.spotify_uri_query = self.__short_uri()
        self.youtube_link = self.__youtube_link()

    def __apple_music_url(self) -> str | None:
        # `urlparse` switches to its bytes path on anything that is not a `str`,
        #  so a payload without `hub.options` used to end with `b""` in a field
        #  declared `str | None`.
        #  https://docs.python.org/3/library/urllib.parse.html#urllib.parse.urlparse
        if self.apple_music_url is None:
            return None

        url_parse_list = list(urlparse(self.apple_music_url))
        url_parse_list[4] = urlencode({}, doseq=True)
        return urlunparse(url_parse_list)

    # Each provider carries one action, so the old path to `actions[1]` resolved
    #  to nothing and left every Spotify field `None`.
    def __spotify_uri(self) -> str | None:
        for provider in self.providers:
            if provider.type == _SPOTIFY and provider.actions:
                return provider.actions[0].uri

        return None

    def __short_uri(self) -> str | None:
        if self.spotify_uri is None:
            return None

        _, found, query = self.spotify_uri.partition(_SPOTIFY_SEARCH)
        return query if found else None

    def __youtube_link(self) -> str:
        for section in self.sections or ():
            if type(section) is VideoSection:
                return section.youtube_url

        # Shazam no longer sends the section: see `YOUTUBE_VIDEO_URL`.
        return YOUTUBE_VIDEO_URL.format(
            track_id=self.key,
            query=quote_plus(f'{self.subtitle} "{self.title}"'),
        )


class ResponseTrack(BaseModel):
    model_config = ConfigDict(extra="allow")

    tag_id: UUID | None = Field(validation_alias="tagid")
    retry_ms: int | None = Field(default=None, validation_alias="retryms")
    location: LocationModel | None = None
    matches: list[MatchModel] = Field(default_factory=list)
    timestamp: int | None = None
    timezone: str | None = None
    track: TrackInfo | None = None

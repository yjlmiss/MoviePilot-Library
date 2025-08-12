from enum import Enum


class MediaType(str, Enum):
    MOVIE = "movie"
    TV = "tv"


class MediaImageType(str, Enum):
    POSTER = "poster_path"
    BACKDROP = "backdrop_path"
    LOGO = "logo_path"


class ModuleType(str, Enum):
    MediaRecognize = "MediaRecognize"


class MediaRecognizeType(str, Enum):
    TMDB = "TMDB"



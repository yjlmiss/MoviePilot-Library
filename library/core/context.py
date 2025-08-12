from dataclasses import dataclass, field
from typing import Dict, List, Optional

from schemas.types import MediaType


@dataclass
class MediaInfo:
    tmdb_info: Dict = field(default_factory=dict)

    # TV-only fields used by scraper compatibility
    episode_groups: List[dict] = field(default_factory=list)
    season_info: List[dict] = field(default_factory=list)
    seasons: Dict[int, List[int]] = field(default_factory=dict)
    number_of_seasons: Optional[int] = None
    season_years: Dict[int, str] = field(default_factory=dict)
    episode_group: Optional[str] = None

    @property
    def tmdb_id(self) -> Optional[int]:
        return self.tmdb_info.get("id")

    @property
    def type(self) -> Optional[MediaType]:
        return self.tmdb_info.get("media_type")

    @property
    def title(self) -> Optional[str]:
        return self.tmdb_info.get("title") or self.tmdb_info.get("name")

    @property
    def original_title(self) -> Optional[str]:
        return self.tmdb_info.get("original_title") or self.tmdb_info.get("original_name")

    @property
    def year(self) -> Optional[str]:
        date = self.tmdb_info.get("release_date") or self.tmdb_info.get("first_air_date")
        return date[:4] if date else None

    @property
    def title_year(self) -> str:
        return f"{self.title} ({self.year})" if self.title and self.year else (self.title or "")

    @property
    def overview(self) -> Optional[str]:
        return self.tmdb_info.get("overview")

    @property
    def genres(self) -> List[Dict]:
        return self.tmdb_info.get("genres") or []

    @property
    def vote_average(self) -> Optional[float]:
        return self.tmdb_info.get("vote_average")

    @property
    def content_rating(self) -> Optional[str]:
        return self.tmdb_info.get("content_rating")

    @property
    def original_language(self) -> Optional[str]:
        return self.tmdb_info.get("original_language")

    @property
    def poster_path(self) -> Optional[str]:
        return self.tmdb_info.get("poster_path")

    @property
    def backdrop_path(self) -> Optional[str]:
        return self.tmdb_info.get("backdrop_path")

    @property
    def logo_path(self) -> Optional[str]:
        return self.tmdb_info.get("logo_path")

    def set_category(self, cat: Dict):
        # placeholder for compatibility
        self.tmdb_info["category"] = cat

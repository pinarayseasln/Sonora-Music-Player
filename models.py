from dataclasses import dataclass
from typing import Optional

@dataclass
class Song:
    id: Optional[int]
    title: str
    artist: str
    audio_filename: str
    cover_filename: Optional[str] = None
    created_at: Optional[str] = None

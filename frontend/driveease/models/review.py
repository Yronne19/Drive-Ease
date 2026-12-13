from dataclasses import dataclass


@dataclass
class Review:
    author: str
    stars: int
    comment: str

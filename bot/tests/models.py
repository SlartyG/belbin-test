from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class TestConfig:
    test_id: str
    title: str
    short_description: str
    instructions: str
    blocks: list[dict[str, list[str] | str]]
    max_points_per_block: int
    is_popular: bool = False
    is_favorite: bool = False
    result_builder: Callable[[list[list[int]]], str] | None = None


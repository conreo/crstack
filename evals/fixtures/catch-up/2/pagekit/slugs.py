"""URL slugs for post titles, built from a pipeline of pluggable strategies."""
import re
from abc import ABC, abstractmethod


class SlugStrategy(ABC):
    @abstractmethod
    def apply(self, text: str) -> str:
        """Return `text` after this step of the pipeline."""


class LowercaseStrategy(SlugStrategy):
    def apply(self, text: str) -> str:
        return text.lower()


class AsciiOnlyStrategy(SlugStrategy):
    def apply(self, text: str) -> str:
        return re.sub(r"[^a-z0-9]", "-", text)


class CollapseStrategy(SlugStrategy):
    def apply(self, text: str) -> str:
        return re.sub(r"-+", "-", text).strip("-")


class StrategyRegistry:
    def __init__(self) -> None:
        self._strategies: dict[str, SlugStrategy] = {}

    def register(self, name: str, strategy: SlugStrategy) -> None:
        self._strategies[name] = strategy

    def pipeline(self, names: list[str]) -> list[SlugStrategy]:
        return [self._strategies[name] for name in names]


REGISTRY = StrategyRegistry()
REGISTRY.register("lower", LowercaseStrategy())
REGISTRY.register("ascii", AsciiOnlyStrategy())
REGISTRY.register("collapse", CollapseStrategy())
DEFAULT_PIPELINE = ["lower", "ascii", "collapse"]


def slugify(title: str, pipeline: list[str] | None = None) -> str:
    text = title
    for strategy in REGISTRY.pipeline(pipeline or DEFAULT_PIPELINE):
        text = strategy.apply(text)
    return text


def unique_slug(title: str, taken: set[str]) -> str:
    slug = slugify(title)
    if slug in taken:
        slug = f"{slug}-{len(taken) + 1}"
    return slug

"""
stemmers.py

Pluggable stemmers. To add a new one:
    1. subclass Stemmer, set `name`, implement _stem()
    2. add it to STEMMERS

The index records which stemmer built it (see save_stemmer_name), and the
search engine loads the same one, so index and query terms always match.
"""

from abc import ABC, abstractmethod
from functools import lru_cache
from pathlib import Path

STEMMER_FEXT = ".stemmer"


class Stemmer(ABC):
    name: str = ""

    def __init__(self, cache_size: int = 1 << 18):
        # The same words repeat constantly, and stemming is slow in pure Python,
        # so cache results per word.
        self.stem = lru_cache(maxsize=cache_size)(self._stem)

    @abstractmethod
    def _stem(self, token: str) -> str:
        """Stems one already-lowercased token"""

    def stem_all(self, tokens: list[str]) -> list[str]:
        stem = self.stem
        return [stem(t) for t in tokens]


class NoStemmer(Stemmer):
    """Leaves tokens unchanged"""
    name = "none"

    def _stem(self, token: str) -> str:
        return token

    def stem_all(self, tokens: list[str]) -> list[str]:
        return tokens


class PorterStemmer(Stemmer):
    """Porter stemming via nltk: learning, learned -> learn"""
    name = "porter"

    def __init__(self, cache_size: int = 1 << 18):
        from nltk.stem import PorterStemmer as _NltkPorter  # only needed if used
        self._porter = _NltkPorter()
        super().__init__(cache_size)

    def _stem(self, token: str) -> str:
        return self._porter.stem(token)


STEMMERS: dict[str, type[Stemmer]] = {
    NoStemmer.name: NoStemmer,
    PorterStemmer.name: PorterStemmer,
}
DEFAULT_STEMMER = PorterStemmer.name


def get_stemmer(name: str) -> Stemmer:
    try:
        return STEMMERS[name]()
    except KeyError:
        raise ValueError(f"unknown stemmer {name!r}, choose from {sorted(STEMMERS)}") from None


def save_stemmer_name(out_dir: Path, name: str, stemmer: Stemmer):
    """Records which stemmer built the index in out_dir/<name>.stemmer"""
    (out_dir / f"{name}{STEMMER_FEXT}").write_text(stemmer.name + "\n", encoding="utf-8")


def load_stemmer(out_dir: Path, name: str) -> Stemmer:
    """
    Loads the stemmer that built the index. Indexes built before this file
    existed weren't stemmed, so a missing file means NoStemmer.
    """
    path = out_dir / f"{name}{STEMMER_FEXT}"
    if not path.exists():
        return NoStemmer()
    return get_stemmer(path.read_text(encoding="utf-8").strip())

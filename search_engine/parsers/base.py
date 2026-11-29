"""
base.py

Abstract Class for document parserss
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class ParsedDocument:
    url: str
    title: str
    important: str
    body: str

class DocumentParser(ABC):
    @abstractmethod
    def parse(self, file_path: Path,
              skip_url: Callable[[str], bool] | None = None) -> ParsedDocument | None:
        """
        Reads a file and returns its text fields.
        If skip_url(url) is True, returns None without parsing the content
        (parsing the HTML is by far the slowest part of indexing).
        """


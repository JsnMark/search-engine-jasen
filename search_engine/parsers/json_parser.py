"""
json_parser.py

Assume all json files have [url, content]
"""

import json
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urldefrag

from search_engine.parsers.base import DocumentParser, ParsedDocument
from search_engine.parsers.html_extractor import extract

class JSONDocumentParser(DocumentParser):
    def __init__(self):
        pass

    def parse(self, file_path: Path,
              skip_url: Callable[[str], bool] | None = None) -> ParsedDocument | None:
        with file_path.open("r", encoding="utf-8") as f:
            doc = json.load(f)
        url, _ = urldefrag(doc["url"])
        if skip_url is not None and skip_url(url):
            return None
        return ParsedDocument(url, **extract(doc["content"]))
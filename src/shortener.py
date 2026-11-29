"""In-memory URL shortener backed by custom hash tables."""

from urllib.parse import urlsplit

from src.base62 import encode
from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable


class Shortener:
    def __init__(self, method: str = "chaining"):
        if method == "chaining":
            table_type = HashTable
        elif method == "linear":
            table_type = LinearProbingHashTable
        else:
            raise ValueError("method must be 'chaining' or 'linear'")
        self.method = method
        self.url_to_code = table_type()
        self.code_to_url = table_type()
        self._next_id = 0

    @staticmethod
    def _validate_url(url: str) -> None:
        if not isinstance(url, str):
            raise ValueError("URL must be a string")
        if not url or len(url) > 2048:
            raise ValueError("URL must contain between 1 and 2048 characters")
        if any(character.isspace() for character in url):
            raise ValueError("URL must not contain whitespace")

        try:
            parsed = urlsplit(url)
            hostname = parsed.hostname
            parsed.port
        except ValueError as error:
            raise ValueError("URL is invalid") from error

        if parsed.scheme.lower() not in ("http", "https") or not hostname:
            raise ValueError("URL must be an absolute HTTP or HTTPS URL with a host")

    def shorten(self, url: str) -> str:
        self._validate_url(url)

        existing_code = self.url_to_code.get(url)
        if existing_code is not None:
            return existing_code

        code = encode(self._next_id)
        self.url_to_code.put(url, code)
        self.code_to_url.put(code, url)
        self._next_id += 1
        return code

    def expand(self, code: str) -> str:
        if not isinstance(code, str):
            raise KeyError(code)
        url = self.code_to_url.get(code)
        if url is None:
            raise KeyError(code)
        return url

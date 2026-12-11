import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from django.conf import settings

MAX_BYTES = 5 * 1024 * 1024


@dataclass
class FetchResult:
    status: int
    body: bytes = b""
    etag: str = ""
    last_modified: str = ""
    content_type: str = ""
    error: str = ""
    headers: dict = field(default_factory=dict)


class FakeFetcher:
    """Renvoie des pages synthétiques enregistrées : aucune requête réseau.

    FakeFetcher.pages[url] = (status, body, etag). Utilisé en local et dans les tests.
    """

    pages: dict = {}

    def fetch(self, url, etag="", last_modified="") -> FetchResult:
        status, body, page_etag = self.pages.get(url, (404, b"", ""))
        if etag and page_etag and etag == page_etag:
            return FetchResult(304, etag=page_etag)
        if isinstance(body, str):
            body = body.encode()
        return FetchResult(status, body, page_etag, "", "text/html; charset=utf-8")


class HttpFetcher:
    """Requête HTTP conditionnelle (If-None-Match / If-Modified-Since), taille et durée bornées."""

    def fetch(self, url, etag="", last_modified="") -> FetchResult:
        # Seuls http et https sont permis (pas de file:, ftp:… : risque de lecture locale).
        if urlsplit(url).scheme not in {"http", "https"}:
            return FetchResult(0, error="schéma d'URL refusé")
        request = urllib.request.Request(  # noqa: S310 - schéma vérifié ci-dessus
            url,
            headers={
                "User-Agent": settings.MONITORING_USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.5",
            },
        )
        if etag:
            request.add_header("If-None-Match", etag)
        if last_modified:
            request.add_header("If-Modified-Since", last_modified)
        try:
            with urllib.request.urlopen(request, timeout=settings.MONITORING_TIMEOUT) as resp:  # noqa: S310
                body = resp.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    return FetchResult(resp.status, error="contenu trop volumineux")
                return FetchResult(
                    resp.status,
                    body,
                    resp.headers.get("ETag", ""),
                    resp.headers.get("Last-Modified", ""),
                    resp.headers.get("Content-Type", ""),
                )
        except urllib.error.HTTPError as exc:
            if exc.code == 304:
                return FetchResult(304, etag=etag, last_modified=last_modified)
            return FetchResult(exc.code, error=f"HTTP {exc.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return FetchResult(0, error=type(exc).__name__)

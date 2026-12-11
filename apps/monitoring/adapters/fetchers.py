import time
import urllib.error
import urllib.request
import urllib.robotparser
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


ROBOTS_TTL = 6 * 3600
_robots_cache: dict = {}  # origine -> (instant, parseur ou None si tout est permis, refus total)


def robots_allows(url: str) -> bool:
    """Respecte robots.txt. Absent (4xx) : tout est permis ; 401/403 ou injoignable : refus."""
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    cached = _robots_cache.get(origin)
    if cached is None or time.monotonic() - cached[0] > ROBOTS_TTL:
        parser, deny_all = None, False
        request = urllib.request.Request(  # noqa: S310 - origine http(s) vérifiée par l'appelant
            origin + "/robots.txt", headers={"User-Agent": settings.MONITORING_USER_AGENT}
        )
        try:
            with urllib.request.urlopen(request, timeout=settings.MONITORING_TIMEOUT) as resp:  # noqa: S310
                parser = urllib.robotparser.RobotFileParser()
                parser.parse(resp.read(512 * 1024).decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as exc:
            deny_all = exc.code in (401, 403) or exc.code >= 500
        except (urllib.error.URLError, TimeoutError, OSError):
            deny_all = True
        cached = (time.monotonic(), parser, deny_all)
        _robots_cache[origin] = cached
    _, parser, deny_all = cached
    if deny_all:
        return False
    return parser is None or parser.can_fetch(settings.MONITORING_USER_AGENT, url)


class HttpFetcher:
    """Requête HTTP conditionnelle (If-None-Match / If-Modified-Since), taille et durée bornées.

    Respecte robots.txt et s'identifie par MONITORING_USER_AGENT. Aucune clé, aucun coût.
    """

    def fetch(self, url, etag="", last_modified="") -> FetchResult:
        # Seuls http et https sont permis (pas de file:, ftp:… : risque de lecture locale).
        if urlsplit(url).scheme not in {"http", "https"}:
            return FetchResult(0, error="schéma d'URL refusé")
        if not robots_allows(url):
            return FetchResult(0, error="refusé par robots.txt (ou robots.txt injoignable)")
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

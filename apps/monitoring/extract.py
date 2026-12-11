"""Extraction légère et locale : texte utile, empreinte, liens PDF, score de pertinence."""

import hashlib
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

SKIP_TAGS = {
    "script",
    "style",
    "noscript",
    "nav",
    "header",
    "footer",
    "aside",
    "svg",
    "form",
    "iframe",
    "template",
}
# Fragments techniques ou dynamiques retirés avant l'empreinte (horodatages, compteurs…).
NOISE = [
    re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b"),
    re.compile(r"(?i)\b(mis à jour|dernière mise à jour|updated)\s*:?[^\n]{0,40}"),
    re.compile(r"(?i)\b\d+\s+(vues|visiteurs|views)\b"),
    re.compile(r"(?i)©\s*\d{4}[^\n]*"),
]

KEYWORDS = {
    "admission": 12,
    "concours": 12,
    "candidature": 12,
    "passerelle": 10,
    "inscription": 8,
    "date limite": 10,
    "dépôt": 6,
    "dossier": 5,
    "présélection": 8,
    "résultats": 6,
    "écrit": 4,
    "oral": 4,
    "frais": 5,
    "pièces": 5,
    "bac+2": 8,
    "bac+3": 8,
    "licence": 5,
    "dut": 5,
    "bts": 5,
    "deug": 5,
    "deust": 5,
    "année": 2,
    "avis": 6,
    "appel": 6,
}
BLOCK_TAGS = {"p", "br", "li", "tr", "h1", "h2", "h3", "h4", "div", "section", "td", "table"}
PDF_HINTS = (
    "avis",
    "concours",
    "admission",
    "candidature",
    "passerelle",
    "reglement",
    "règlement",
    "calendrier",
    "inscription",
    "appel",
)


class _TextAndLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._href = None
        self._anchor: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._anchor = []
        if tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self.skip:
            self.skip -= 1
        if tag in BLOCK_TAGS:
            self.parts.append("\n")
        if tag == "a" and self._href:
            self.links.append((self._href, " ".join(self._anchor).strip()))
            self._href = None

    def handle_data(self, data):
        if self.skip:
            return
        self.parts.append(data)
        if self._href is not None:
            self._anchor.append(data.strip())


def parse_html(body: bytes) -> tuple[str, list[tuple[str, str]]]:
    parser = _TextAndLinks()
    parser.feed(body.decode("utf-8", errors="replace"))
    return "".join(parser.parts), parser.links


def normalise(text: str) -> str:
    for pattern in NOISE:
        text = pattern.sub(" ", text)
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def relevance_score(text: str) -> tuple[int, list[str]]:
    lowered = text.lower()
    score, reasons = 0, []
    for word, weight in KEYWORDS.items():
        if word in lowered:
            score += weight
            reasons.append(word)
    if re.search(r"\b20\d{2}\b", lowered):
        score += 6
        reasons.append("année")
    return min(score, 100), reasons


def normalise_url(base: str, href: str) -> str | None:
    url = urljoin(base, href)
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"}:
        return None
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path, parts.query, ""))


def pdf_candidates(base_url: str, links, page_score: int):
    """PDF plausibles uniquement : contexte d'une page pertinente ou intitulé évocateur."""
    found = {}
    for href, anchor in links:
        url = normalise_url(base_url, href or "")
        if not url or not urlsplit(url).path.lower().endswith(".pdf"):
            continue
        haystack = f"{url} {anchor}".lower()
        hints = [h for h in PDF_HINTS if h in haystack]
        score = min(100, page_score // 2 + 15 * len(hints))
        reasons = hints + (["page pertinente"] if page_score >= 40 else [])
        if score > found.get(url, (0, []))[0]:
            found[url] = (score, reasons, anchor[:300])
    return found


MAX_PDF_PAGES = 40


def pdf_text(body: bytes) -> str:
    """Texte d'un PDF (40 pages au plus). Un PDF scanné ou illisible donne une chaîne vide."""
    import io
    import logging

    from pypdf import PdfReader

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    try:
        reader = PdfReader(io.BytesIO(body))
        if reader.is_encrypted:
            return ""
        pages = reader.pages[:MAX_PDF_PAGES]
        return "\n".join((page.extract_text() or "") for page in pages)
    except Exception:  # noqa: BLE001 - un PDF malformé ne doit pas interrompre la veille
        return ""

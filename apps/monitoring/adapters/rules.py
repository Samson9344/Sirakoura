"""Analyse locale par règles : gratuite, sans réseau, sans clé.

Repère les dates écrites en français dans un avis (« 22 juin 2026 », « 03/08/2026 »,
« du 3 au 15 juillet 2026 ») et les classe d'après les mots de la même phrase. Chaque date
proposée porte l'extrait exact comme preuve ; rien n'est publié sans validation humaine.
Les règles se trompent parfois de catégorie : c'est la relecture qui tranche.
"""

import re
from datetime import date

from django.utils import timezone

from .analyzers import AnalysisResult

MONTHS = {
    "janvier": 1,
    "fevrier": 2,
    "février": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "aout": 8,
    "août": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "decembre": 12,
    "décembre": 12,
}
_M = "|".join(sorted(MONTHS, key=len, reverse=True))
TEXT_DATE = re.compile(rf"\b(\d{{1,2}})(?:er)?\s+({_M})\s+(\d{{4}})\b", re.IGNORECASE)
NUM_DATE = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b")
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
# « du 3 au 15 juillet 2026 » : le premier jour emprunte le mois et l'année du second.
SHORT_RANGE = re.compile(
    rf"\bdu\s+(\d{{1,2}})(?:er)?\s+au\s+(\d{{1,2}})(?:er)?\s+({_M})\s+(\d{{4}})\b", re.IGNORECASE
)
RANGE_WORDS = re.compile(r"\b(du|entre|à partir du|depuis le)\b.*\b(au|et|jusqu)", re.IGNORECASE)

# Phrases qui parlent de l'âge ou de l'année d'un diplôme, pas d'une échéance.
IGNORE = re.compile(r"(?i)\bnée?\b|\bné\(e\)|âgée?s?\b|naissance|obtenu")

RULES = [  # (catégorie, motifs) : la première qui correspond l'emporte
    ("enrolment", r"inscription (administrative|définitive)|inscriptions? des admis"),
    ("results", r"résultat|liste (des|principale|définitive|d'attente)|admis|affichage"),
    ("exam", r"écrit|épreuve|oral|entretien|concours aura lieu|se déroulera|date du concours"),
    (
        "application",
        r"date limite|dépôt|candidature|pré-?inscription|inscription en ligne|dossier|clôture|"
        r"ouverture|plateforme|postuler",
    ),
]
CLOSE_WORDS = re.compile(r"(?i)limite|clôture|avant le|au plus tard|jusqu")
OPEN_WORDS = re.compile(r"(?i)ouverture|à partir du|à compter du|début")
TITLES = {
    ("application", "open"): "Ouverture des candidatures",
    ("application", "close"): "Date limite de candidature",
    ("application", "other"): "Candidature",
    ("exam", "other"): "Épreuve de sélection",
    ("results", "other"): "Publication des résultats",
    ("enrolment", "other"): "Inscription des admis",
}


def _safe_date(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def find_dates(sentence: str):
    """Dates de la phrase, dans l'ordre où elles apparaissent : [(position, date)]."""
    found = []
    for m in SHORT_RANGE.finditer(sentence):
        month = MONTHS[m.group(3).lower()]
        found.append((m.start(1), _safe_date(m.group(4), month, m.group(1))))
    for m in TEXT_DATE.finditer(sentence):
        found.append((m.start(), _safe_date(m.group(3), MONTHS[m.group(2).lower()], m.group(1))))
    for m in NUM_DATE.finditer(sentence):
        found.append((m.start(), _safe_date(m.group(3), m.group(2), m.group(1))))
    for m in ISO_DATE.finditer(sentence):
        found.append((m.start(), _safe_date(m.group(1), m.group(2), m.group(3))))
    seen, result = set(), []
    for pos, day in sorted(found, key=lambda x: x[0]):
        if day and day not in seen:
            seen.add(day)
            result.append((pos, day))
    return result


def _sentences(text: str):
    for line in text.splitlines():
        for part in re.split(r"(?<=[.;!?])\s+(?=[A-ZÉÈÀ0-9•\-])", line):
            part = part.strip()
            if part:
                yield part


def classify(sentence: str):
    lowered = sentence.lower()
    for category, pattern in RULES:
        if re.search(pattern, lowered):
            return category
    return None


class RuleAnalyzer:
    name = "rules"
    local = True  # aucun coût, aucun réseau : jamais compté dans les quotas

    def analyse(self, text: str, context: dict) -> AnalysisResult:
        today = timezone.localdate()
        events, seen = [], set()
        for sentence in _sentences(text):
            if IGNORE.search(sentence):
                continue
            dates = [
                (pos, d)
                for pos, d in find_dates(sentence)
                if today.year - 1 <= d.year <= today.year + 2
            ]
            if not dates:
                continue
            category = classify(sentence)
            if category is None:
                continue
            evidence = sentence[:400]
            if category == "application" and len(dates) >= 2 and RANGE_WORDS.search(sentence):
                pairs = [(dates[0][1], "open"), (dates[-1][1], "close")]
            elif category == "application":
                kind = (
                    "close"
                    if CLOSE_WORDS.search(sentence)
                    else "open"
                    if OPEN_WORDS.search(sentence)
                    else "other"
                )
                pairs = [(d, kind) for _, d in dates]
            else:
                pairs = [(d, "other") for _, d in dates]
            for day, kind in pairs:
                key = (category, kind, day)
                if key in seen:
                    continue
                seen.add(key)
                events.append(
                    {
                        "category": category,
                        "kind": kind,
                        "title": TITLES[(category, kind)],
                        "date": day.isoformat(),
                        "evidence": evidence,
                    }
                )
        return AnalysisResult({"events": events} if events else {})

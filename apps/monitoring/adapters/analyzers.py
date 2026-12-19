"""Analyse approfondie : extraction structurée, avec preuve, sans invention."""

import json
import re
import urllib.request
from dataclasses import dataclass, field

from django.conf import settings

from . import ProviderDisabled

EXPECTED_KEYS = (
    "establishment",
    "program",
    "campaign",
    "procedure",
    "accepted_diplomas",
    "specialties",
    "conditions",
    "entry_level",
    "events",
    "fees",
    "documents",
)

SYSTEM_PROMPT = (
    "Tu extrais des informations d'admission d'un texte officiel marocain. Réponds en JSON. "
    'Pour chaque champ, donne {"value": ..., "evidence": "extrait exact", '
    '"location": "page ou section"} ou null si l\'information n\'apparaît pas clairement. '
    "N'invente jamais une valeur. Les dates au format AAAA-MM-JJ. Champs : "
    + ", ".join(EXPECTED_KEYS)
    + ". 'events' est une liste d'objets "
    "{category: application|exam|results|enrolment, kind: open|close|other, title, date, "
    "evidence}."
)


@dataclass
class AnalysisResult:
    fields: dict = field(default_factory=dict)
    tokens_in: int = 0
    tokens_out: int = 0


class FakeAnalyzer:
    """Ne lit que des marqueurs explicites dans le texte : utile pour démontrer le flux.

    Ligne « DATE_LIMITE: 2027-06-30 » → proposition de date limite, avec la ligne comme preuve.
    """

    name = "fake"

    def analyse(self, text: str, context: dict) -> AnalysisResult:
        events = []
        for line in text.splitlines():
            match = re.match(r"\s*DATE_LIMITE:\s*(\d{4}-\d{2}-\d{2})", line, re.IGNORECASE)
            if match:
                value = match.group(1)
                events.append(
                    {
                        "category": "application",
                        "kind": "close",
                        "title": "Date limite de dépôt",
                        "date": value,
                        "evidence": line.strip(),
                    }
                )
        return AnalysisResult({"events": events} if events else {})


class DeepSeekAnalyzer:
    """Appel facturable : refusé sans clé, sans autorisation explicite et sans activation."""

    name = "deepseek"

    def analyse(self, text: str, context: dict) -> AnalysisResult:
        if not settings.DEEPSEEK_API_KEY:
            raise ProviderDisabled("Aucune clé DeepSeek configurée.")
        if not settings.ALLOW_BILLABLE_CALLS:
            raise ProviderDisabled("Appels facturables non autorisés (SIRAKOURA_ALLOW_BILLABLE).")
        payload = {
            "model": settings.DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(
                        {"context": context, "text": text[:60000]}, ensure_ascii=False
                    ),
                },
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        }
        if not settings.DEEPSEEK_BASE_URL.startswith("https://"):
            raise ProviderDisabled("DEEPSEEK_BASE_URL doit être en https.")
        request = urllib.request.Request(  # noqa: S310 - https imposé ci-dessus
            settings.DEEPSEEK_BASE_URL.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=90) as resp:  # noqa: S310
            data = json.loads(resp.read())
        usage = data.get("usage", {})
        content = data["choices"][0]["message"]["content"]
        return AnalysisResult(
            json.loads(content), usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        )

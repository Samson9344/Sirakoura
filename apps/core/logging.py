"""Journalisation structurée (JSON) avec masquage systématique des secrets."""

import json
import logging
import re
from datetime import UTC, datetime

SECRET_PATTERNS = [
    # clés d'API usuelles (sk-..., Bearer ..., api_key=...)
    re.compile(r"(?i)\b(sk|pk|rk)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=\-]{8,}"),
    re.compile(
        r"(?i)((?:api[_-]?key|token|secret|password|passwd|mot_de_passe)\s*[=:]\s*)([^\s&,;\"']+)"
    ),
]
REDACTED = "[MASQUÉ]"


def redact(text: str) -> str:
    text = SECRET_PATTERNS[0].sub(REDACTED, text)
    text = SECRET_PATTERNS[1].sub(lambda m: m.group(1) + REDACTED, text)
    text = SECRET_PATTERNS[2].sub(lambda m: m.group(1) + REDACTED, text)
    return text


class RedactSecretsFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - ne jamais casser la journalisation
            return True
        record.msg = redact(message)
        record.args = ()
        return True


class JsonFormatter(logging.Formatter):
    RESERVED = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage()),
        }
        for key, value in vars(record).items():
            if key not in self.RESERVED and not key.startswith("_"):
                payload[key] = (
                    value if isinstance(value, (int, float, bool)) else redact(str(value))
                )
        if record.exc_info:
            payload["exc"] = redact(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)

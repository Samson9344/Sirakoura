from django import template
from django.http import QueryDict

register = template.Library()


@register.filter
def get(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.simple_tag(takes_context=True)
def query(context, **changes):
    """Recompose la chaîne de requête courante en remplaçant ou retirant des paramètres."""
    params: QueryDict = context["request"].GET.copy()
    for key, value in changes.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    params.pop("page", None) if "page" not in changes else None
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"


@register.simple_tag(takes_context=True)
def query_without(context, key):
    params: QueryDict = context["request"].GET.copy()
    params.pop(key, None)
    params.pop("page", None)
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"


@register.filter
def proposal_value(value):
    """Rend lisible la valeur d'une proposition de veille (date, liste, texte)."""
    from datetime import date

    if isinstance(value, dict) and "date" in value:
        try:
            shown = date.fromisoformat(value["date"]).strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            shown = str(value["date"])
        title = value.get("title")
        return f"{shown} · {title}" if title else shown
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    if isinstance(value, dict):
        return " · ".join(f"{k} : {v}" for k, v in value.items())
    return "" if value is None else str(value)

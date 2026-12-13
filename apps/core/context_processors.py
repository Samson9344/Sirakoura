import re

from django.conf import settings

SOCIAL_LABELS = {
    "instagram": "Instagram",
    "facebook": "Facebook",
    "linkedin": "LinkedIn",
    "youtube": "YouTube",
    "tiktok": "TikTok",
}


def whatsapp_url(number: str) -> str:
    """Lien wa.me à partir d'un numéro marocain écrit librement (07 81…, +212 7 81…)."""
    digits = re.sub(r"\D", "", number)
    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = "212" + digits[1:]
    return f"https://wa.me/{digits}" if digits else ""


def contact_links() -> list[dict]:
    links = []
    if settings.CONTACT_EMAIL:
        links.append(
            {
                "icon": "mail",
                "label": f"E-mail : {settings.CONTACT_EMAIL}",
                "url": f"mailto:{settings.CONTACT_EMAIL}",
                "external": False,
            }
        )
    if settings.CONTACT_WHATSAPP:
        links.append(
            {
                "icon": "whatsapp",
                "label": f"WhatsApp : {settings.CONTACT_WHATSAPP}",
                "url": whatsapp_url(settings.CONTACT_WHATSAPP),
                "external": True,
            }
        )
    for key, label in SOCIAL_LABELS.items():
        url = settings.SOCIAL_LINKS.get(key, "")
        if url:
            links.append(
                {"icon": key, "label": f"Sirakoura sur {label}", "url": url, "external": True}
            )
    return links


def site(request):
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": settings.SITE_TAGLINE,
        "DEMO_MODE": settings.DEMO_MODE,
        "CONTACT_EMAIL": settings.CONTACT_EMAIL,
        "CONTACT_WHATSAPP": settings.CONTACT_WHATSAPP,
        "CONTACT_WHATSAPP_URL": whatsapp_url(settings.CONTACT_WHATSAPP),
        "SIGNUP_FORM_URL": settings.SIGNUP_FORM_URL,
        "CONTACT_LINKS": contact_links(),
    }

"""Éléments PWA servis à la racine pour couvrir tout le site."""

from django.conf import settings
from django.contrib.staticfiles import finders
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET

# Incrémenter à chaque changement des fichiers pré-cachés.
SW_VERSION = "sirakoura-v1"


@require_GET
@cache_control(max_age=3600, public=True)
def manifest(request):
    return JsonResponse(
        {
            "name": "Sirakoura · admissions parallèles",
            "short_name": "Sirakoura",
            "description": settings.SITE_TAGLINE,
            "lang": "fr",
            "start_url": "/?source=pwa",
            "scope": "/",
            "display": "standalone",
            "background_color": "#F6F1E7",
            "theme_color": "#173A2E",
            "icons": [
                {
                    "src": static("icons/pwa/icon-192.png"),
                    "sizes": "192x192",
                    "type": "image/png",
                    "purpose": "any maskable",
                },
                {
                    "src": static("icons/pwa/icon-512.png"),
                    "sizes": "512x512",
                    "type": "image/png",
                    "purpose": "any maskable",
                },
            ],
        },
        content_type="application/manifest+json",
        json_dumps_params={"ensure_ascii": False},
    )


@require_GET
@cache_control(no_cache=True)
def service_worker(request):
    path = finders.find("js/sw.js")
    with open(path, encoding="utf-8") as handle:
        body = handle.read()
    precache = [
        static(p)
        for p in (
            "css/fonts.css",
            "css/tokens.css",
            "css/base.css",
            "css/components.css",
            "icons/sprite.svg",
            "icons/pwa/icon-192.png",
            "img/favicon.svg",
        )
    ]
    body = body.replace("__VERSION__", SW_VERSION).replace(
        "__PRECACHE__", ",".join(f'"{u}"' for u in precache + ["/hors-ligne/"])
    )
    response = HttpResponse(body, content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    return response


@require_GET
def offline(request):
    return render(request, "core/offline.html")

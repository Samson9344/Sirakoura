from django.urls import path

from apps.catalog.views import home

from . import pwa, views

app_name = "core"
urlpatterns = [
    path("", home, name="home"),
    path("sante/", views.health, name="health"),
    path("manifest.webmanifest", pwa.manifest, name="manifest"),
    path("sw.js", pwa.service_worker, name="service_worker"),
    path("hors-ligne/", pwa.offline, name="offline"),
]

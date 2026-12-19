from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = "catalog"
urlpatterns = [
    path("calendrier/", views.calendar_view, name="calendar"),
    path("catalogue/", views.catalogue, name="catalogue"),
    path("catalogue/historique/", views.history, name="history"),
    path("opportunites/<slug:slug>-<int:year>/", views.opportunity, name="opportunity"),
    path(
        "confidentialite/",
        TemplateView.as_view(template_name="catalog/privacy.html"),
        name="privacy",
    ),
    path("a-propos/", TemplateView.as_view(template_name="catalog/about.html"), name="about"),
]

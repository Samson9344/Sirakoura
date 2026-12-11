from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import TemplateView

from apps.students.views import space

from . import views

app_name = "accounts"
urlpatterns = [
    path("connexion/", views.LoginView.as_view(), name="login"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("connexion/suite/", views.after_login, name="after_login"),
    path("activation/<str:token>/", views.activate, name="activate"),
    path(
        "mot-de-passe/oublie/",
        TemplateView.as_view(template_name="accounts/password_forgotten.html"),
        name="password_forgotten",
    ),
    path("mon-espace/", space, name="space"),
    path(
        "mon-espace/compte/mot-de-passe/",
        views.PasswordChangeView.as_view(),
        name="password_change",
    ),
]

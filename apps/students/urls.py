from django.urls import path

from . import views

app_name = "students"
urlpatterns = [
    path("mon-espace/profil/", views.profile, name="profile"),
    path("mon-espace/favoris/", views.favourites, name="favourites"),
    path("mon-espace/favoris/<int:pk>/basculer/", views.toggle_favourite, name="toggle_favourite"),
    path("mon-espace/retour/", views.feedback, name="feedback"),
    path("mon-espace/compte/", views.account, name="account"),
]

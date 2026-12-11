from django.urls import path

from . import views

app_name = "backoffice"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("securite/configurer/", views.mfa_setup, name="mfa_setup"),
    path("securite/verification/", views.mfa_verify, name="mfa_verify"),
    path("comptes/", views.account_list, name="account_list"),
    path("comptes/nouvel-etudiant/", views.student_create, name="student_create"),
    path("comptes/nouveau-membre/", views.staff_create, name="staff_create"),
    path("comptes/<int:pk>/", views.account_detail, name="account_detail"),
    path("comptes/<int:pk>/etat/", views.account_status, name="account_status"),
    path("comptes/<int:pk>/lien/", views.account_issue_link, name="account_issue_link"),
]

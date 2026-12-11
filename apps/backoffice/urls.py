from django.urls import path

from . import catalog_views as cv
from . import student_views as sv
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
    path("catalogue/", cv.opportunity_list, name="opportunity_list"),
    path("catalogue/nouvelle/", cv.opportunity_create, name="opportunity_create"),
    path("catalogue/<int:pk>/", cv.opportunity_detail, name="opportunity_detail"),
    path("catalogue/<int:pk>/modifier/", cv.opportunity_edit, name="opportunity_edit"),
    path("catalogue/<int:pk>/echeances/", cv.opportunity_events, name="opportunity_events"),
    path("catalogue/<int:pk>/sources/", cv.opportunity_source_add, name="opportunity_source_add"),
    path(
        "catalogue/<int:pk>/provenance/<str:field>/",
        cv.opportunity_provenance,
        name="opportunity_provenance",
    ),
    path(
        "catalogue/<int:pk>/action/<str:action>/", cv.opportunity_action, name="opportunity_action"
    ),
    path("etablissements/", cv.institution_list, name="institution_list"),
    path("etablissements/nouveau/", cv.institution_form, name="institution_create"),
    path("etablissements/<int:pk>/", cv.institution_form, name="institution_edit"),
    path("formations/", cv.program_list, name="program_list"),
    path("formations/nouvelle/", cv.program_form, name="program_create"),
    path("formations/<int:pk>/", cv.program_form, name="program_edit"),
    path("retours/", sv.feedback_list, name="feedback_list"),
    path("retours/<int:pk>/statut/", sv.feedback_status, name="feedback_status"),
    path("comptes/<int:pk>/profil/", sv.student_profile, name="student_profile"),
    path("suppressions/", sv.deletion_requests, name="deletion_requests"),
    path("suppressions/<int:pk>/traiter/", sv.deletion_handle, name="deletion_handle"),
]

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django_otp.admin import OTPAdminSite

# L'admin Django brut n'est qu'un outil de secours, réservé aux superutilisateurs vérifiés par OTP.
admin.site.__class__ = OTPAdminSite

urlpatterns = [
    path("", include("apps.core.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.catalog.urls")),
    path("", include("apps.students.urls")),
    path("gestion/", include("apps.backoffice.urls")),
    path(settings.EMERGENCY_ADMIN_PATH, admin.site.urls),
]

from django.shortcuts import redirect
from django.urls import reverse
from django_otp import user_has_device


class StaffMFAMiddleware:
    """Toute page de /gestion/ exige un membre de l'équipe vérifié par double authentification.

    Sans appareil TOTP configuré, le membre est d'abord conduit à la page de configuration.
    """

    OPEN_NAMES = {"backoffice:mfa_setup", "backoffice:mfa_verify"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        prefix = reverse("backoffice:dashboard")
        if request.path.startswith(prefix):
            user = request.user
            if not user.is_authenticated:
                return redirect(f"{reverse('accounts:login')}?next={request.path}")
            if not user.is_staff:
                from django.http import HttpResponseForbidden

                return HttpResponseForbidden("Accès réservé à l'équipe Minara.")
            open_paths = {reverse(name) for name in self.OPEN_NAMES}
            if not user.is_verified() and request.path not in open_paths:
                target = (
                    "backoffice:mfa_verify" if user_has_device(user) else "backoffice:mfa_setup"
                )
                return redirect(target)
        return self.get_response(request)

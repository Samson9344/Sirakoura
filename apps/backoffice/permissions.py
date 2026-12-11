from functools import wraps

from django.core.exceptions import PermissionDenied

from apps.accounts.models import ROLE_ADMIN, ROLE_EDITOR


def role_required(*roles):
    """Contrôle côté serveur : l'utilisateur doit être de l'équipe et avoir l'un des rôles."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not (user.is_authenticated and user.is_staff):
                raise PermissionDenied
            if not any(user.has_role(r) for r in roles):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


team_member = role_required(ROLE_EDITOR, ROLE_ADMIN)
team_admin = role_required(ROLE_ADMIN)

from config.env import env_bool, env_int

from .base import *  # noqa: F403

DEBUG = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env_int("DJANGO_HSTS_SECONDS", 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Préchargement HSTS : inscription quasi irréversible dans les navigateurs, à décider par Minara
# une fois le domaine définitif en place. HSTS lui-même reste actif (un an).
SILENCED_SYSTEM_CHECKS = ["security.W021"]

"""Paramètres communs à tous les environnements de Sirakoura."""

from pathlib import Path

from config.env import env, env_bool, env_int, env_list

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "axes",
    "procrastinate.contrib.django",
    "apps.core",
    "apps.accounts",
    "apps.audit",
    "apps.backoffice",
    "apps.catalog",
    "apps.provenance",
    "apps.students",
    "apps.feedback",
    "apps.monitoring",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.SecurityHeadersMiddleware",
    "apps.accounts.middleware.AccountStatusMiddleware",
    "apps.backoffice.middleware.StaffMFAMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "builtins": ["apps.catalog.templatetags.carnet"],
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "sirakoura"),
        "USER": env("POSTGRES_USER", "sirakoura"),
        "PASSWORD": env("POSTGRES_PASSWORD", ""),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": env_int("POSTGRES_CONN_MAX_AGE", 60),
        "CONN_HEALTH_CHECKS": True,
    }
}

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:after_login"
LOGOUT_REDIRECT_URL = "core:home"

# Limitation des tentatives de connexion (django-axes)
AXES_FAILURE_LIMIT = env_int("AXES_FAILURE_LIMIT", 5)
AXES_COOLOFF_TIME = 0.25  # heures (15 minutes)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_USERNAME_FORM_FIELD = "username"
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "accounts/lockout.html"
AXES_VERBOSE = False

# Liens d'activation et de réinitialisation
ACTIVATION_TOKEN_TTL_HOURS = env_int("ACTIVATION_TOKEN_TTL_HOURS", 72)

# Sessions et cookies
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Casablanca"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
# Fichiers privés (PDF de veille) : hors de toute racine web, jamais servis directement.
PRIVATE_STORAGE_ROOT = Path(env("PRIVATE_STORAGE_ROOT", str(BASE_DIR / "var" / "private")))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Tâches asynchrones : Procrastinate sur PostgreSQL (aucun broker)
PROCRASTINATE_ON_APP_READY = "apps.core.tasks.on_app_ready"

# Identité du site
SITE_NAME = "Sirakoura"
SITE_TAGLINE = "Une nouvelle voie vers votre avenir."

# Contact public de Minara et liens du pied de page. Un réseau sans adresse n'est pas affiché.
CONTACT_EMAIL = env("CONTACT_EMAIL", "contact.minara01@gmail.com")
CONTACT_WHATSAPP = env("CONTACT_WHATSAPP", "07 81 58 42 48")
SIGNUP_FORM_URL = env("SIGNUP_FORM_URL", "https://forms.gle/b96rVLFBbHc9jSr56")
SOCIAL_LINKS = {
    "instagram": env("SOCIAL_INSTAGRAM_URL", ""),
    "facebook": env("SOCIAL_FACEBOOK_URL", ""),
    "linkedin": env("SOCIAL_LINKEDIN_URL", ""),
    "youtube": env("SOCIAL_YOUTUBE_URL", ""),
    "tiktok": env("SOCIAL_TIKTOK_URL", ""),
}
DEMO_MODE = env_bool("SIRAKOURA_DEMO_MODE", False)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"redact": {"()": "apps.core.logging.RedactSecretsFilter"}},
    "formatters": {"json": {"()": "apps.core.logging.JsonFormatter"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "json", "filters": ["redact"]},
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
    "loggers": {
        "django.request": {"level": "WARNING"},
        "axes": {"level": "WARNING"},
        "procrastinate": {"level": "WARNING"},
    },
}

# Chemin de l'admin Django de secours (superutilisateurs + OTP uniquement)
EMERGENCY_ADMIN_PATH = env("DJANGO_ADMIN_PATH", "secours/")


# ---------------------------------------------------------------- Veille (lot E)
# Adaptateurs factices par défaut : aucun appel réseau ni coût en local.
MONITORING_FETCHER = env("MONITORING_FETCHER", "apps.monitoring.adapters.fetchers.FakeFetcher")
MONITORING_ANALYZER = env("MONITORING_ANALYZER", "apps.monitoring.adapters.analyzers.FakeAnalyzer")
MONITORING_SEARCH = env("MONITORING_SEARCH", "apps.monitoring.adapters.search.FakeSearch")
MONITORING_USER_AGENT = env("MONITORING_USER_AGENT", "SirakouraBot/0.1 (+veille Minara)")
MONITORING_TIMEOUT = env_int("MONITORING_TIMEOUT", 20)
DEEPSEEK_API_KEY = env("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = env("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = env("DEEPSEEK_MODEL", "deepseek-flash")
SEARCH_API_KEY = env("SEARCH_API_KEY", "")
# Garde-fou : aucun appel facturable sans autorisation explicite de Minara.
ALLOW_BILLABLE_CALLS = env_bool("SIRAKOURA_ALLOW_BILLABLE", False)

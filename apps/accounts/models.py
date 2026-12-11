import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models import Q
from django.utils import timezone

ROLE_EDITOR = "editeur"
ROLE_ADMIN = "administrateur"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        if password:
            user.set_password(password)
        else:
            # Aucun mot de passe connu de l'équipe : l'étudiant le définit via un lien d'activation.
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True)
        return self._create_user(email, password, **extra)

    def get_by_natural_key(self, username):
        return self.get(**{f"{self.model.USERNAME_FIELD}__iexact": username})


class User(AbstractBaseUser, PermissionsMixin):
    class Status(models.TextChoices):
        ACTIVE = "active", "Actif"
        SUSPENDED = "suspended", "Suspendu"
        DISABLED = "disabled", "Désactivé"

    email = models.EmailField("adresse e-mail", unique=True)
    full_name = models.CharField("nom complet", max_length=150, blank=True)
    status = models.CharField(
        "état du compte", max_length=12, choices=Status.choices, default=Status.ACTIVE
    )
    is_active = models.BooleanField(default=True, editable=False)
    is_staff = models.BooleanField("membre de l'équipe Minara", default=False)
    date_joined = models.DateTimeField("créé le", default=timezone.now)
    created_by = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name="créé par",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "utilisateur"
        ordering = ["email"]

    def __str__(self):
        return self.full_name or self.email

    def save(self, *args, **kwargs):
        # is_active (utilisé par Django pour refuser la connexion) découle toujours de l'état.
        self.is_active = self.status == self.Status.ACTIVE
        if kwargs.get("update_fields") is not None and "status" in kwargs["update_fields"]:
            kwargs["update_fields"] = {*kwargs["update_fields"], "is_active"}
        super().save(*args, **kwargs)

    @property
    def is_student(self) -> bool:
        return not self.is_staff

    def has_role(self, role: str) -> bool:
        if self.is_superuser:
            return True
        return self.groups.filter(name=role).exists()

    @property
    def is_team_admin(self) -> bool:
        return self.is_staff and self.has_role(ROLE_ADMIN)


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class ActivationTokenQuerySet(models.QuerySet):
    def valid(self):
        return self.filter(used_at__isnull=True, expires_at__gt=timezone.now())

    def purge(self) -> int:
        deleted, _ = self.filter(
            Q(used_at__isnull=False) | Q(expires_at__lte=timezone.now())
        ).delete()
        return deleted

    def issue(self, user, purpose, created_by=None):
        """Crée un lien unique et temporaire ; renvoie (jeton, valeur brute à transmettre).

        Seul le hash est stocké : la valeur brute n'est montrée qu'une fois à l'équipe,
        qui la transmet par ses propres moyens. Les liens précédents sont invalidés.
        """
        self.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        raw = secrets.token_urlsafe(32)
        token = self.create(
            user=user,
            purpose=purpose,
            token_hash=_hash_token(raw),
            created_by=created_by,
            expires_at=timezone.now() + timedelta(hours=settings.ACTIVATION_TOKEN_TTL_HOURS),
        )
        return token, raw

    def find_valid(self, raw: str):
        return self.valid().select_related("user").filter(token_hash=_hash_token(raw)).first()


class ActivationToken(models.Model):
    class Purpose(models.TextChoices):
        ACTIVATION = "activation", "Activation du compte"
        RESET = "reset", "Réinitialisation du mot de passe"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activation_tokens"
    )
    purpose = models.CharField(max_length=12, choices=Purpose.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    objects = ActivationTokenQuerySet.as_manager()

    class Meta:
        verbose_name = "lien d'activation"
        indexes = [models.Index(fields=["user", "used_at"])]

    def __str__(self):
        # Jamais la valeur du jeton : seulement son objet et son propriétaire.
        return f"{self.get_purpose_display()} · {self.user_id}"

    def mark_used(self):
        self.used_at = timezone.now()
        self.save(update_fields=["used_at"])

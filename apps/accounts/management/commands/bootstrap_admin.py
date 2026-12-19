from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import reverse

from apps.accounts.models import ROLE_ADMIN, ActivationToken, User
from apps.audit.models import AuditEvent


class Command(BaseCommand):
    help = (
        "Crée le premier administrateur sans mot de passe et affiche un lien d'activation "
        "à usage unique. Refuse de s'exécuter si un administrateur existe déjà."
    )

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--nom", default="", help="Nom complet")
        parser.add_argument(
            "--base-url",
            default="http://localhost:8000",
            help="Adresse publique du site, pour construire le lien",
        )

    def handle(self, *args, email, nom, base_url, **options):
        if User.objects.filter(groups__name=ROLE_ADMIN).exists():
            raise CommandError(
                "Un administrateur existe déjà. Lien perdu, expiré ou mot de passe non "
                "enregistré : python manage.py issue_link <email> (--reset-totp si besoin)."
            )
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("Un compte existe déjà avec cette adresse.")
        with transaction.atomic():
            user = User.objects.create_user(email, full_name=nom, is_staff=True)
            user.groups.add(Group.objects.get(name=ROLE_ADMIN))
            token, raw = ActivationToken.objects.issue(user, ActivationToken.Purpose.ACTIVATION)
            AuditEvent.objects.create(
                action="account.bootstrap_admin",
                target_type="accounts.user",
                target_id=str(user.pk),
                target_label=user.email,
            )
        url = base_url.rstrip("/") + reverse("accounts:activate", args=[raw])
        self.stdout.write(self.style.SUCCESS("Administrateur créé."))
        self.stdout.write(
            f"Lien d'activation (valable {settings.ACTIVATION_TOKEN_TTL_HOURS} h, une seule fois) :"
        )
        self.stdout.write(url)

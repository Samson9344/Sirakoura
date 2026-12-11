"""Secours en ligne de commande : nouveau lien d'accès pour un compte existant.

À utiliser quand personne ne peut le faire depuis /gestion/ (premier administrateur bloqué,
lien expiré ou perdu, téléphone TOTP perdu). Les liens précédents sont invalidés.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import reverse
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts.models import ActivationToken, User
from apps.audit.models import AuditEvent


class Command(BaseCommand):
    help = (
        "Affiche un nouveau lien d'accès à usage unique pour un compte existant "
        "(le mot de passe est choisi en ouvrant le lien)."
    )

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument(
            "--reset-totp",
            action="store_true",
            help="Supprime aussi la double authentification : à reconfigurer à la connexion.",
        )
        parser.add_argument(
            "--base-url",
            default="http://localhost:8000",
            help="Adresse du site, pour construire le lien",
        )

    def handle(self, *args, email, reset_totp, base_url, **options):
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError("Aucun compte avec cette adresse.")
        if not user.is_active:
            raise CommandError("Ce compte est suspendu ou désactivé : réactivez-le d'abord.")
        purpose = (
            ActivationToken.Purpose.RESET
            if user.has_usable_password()
            else ActivationToken.Purpose.ACTIVATION
        )
        with transaction.atomic():
            _, raw = ActivationToken.objects.issue(user, purpose)
            removed = 0
            if reset_totp:
                removed, _ = TOTPDevice.objects.filter(user=user).delete()
            AuditEvent.objects.create(
                action="account.link_issued_cli",
                target_type="accounts.user",
                target_id=str(user.pk),
                target_label=user.email,
                metadata={"purpose": purpose, "totp_reset": bool(removed)},
            )
        url = base_url.rstrip("/") + reverse("accounts:activate", args=[raw])
        self.stdout.write(self.style.SUCCESS(f"Nouveau lien pour {user.email}."))
        if removed:
            self.stdout.write("Double authentification supprimée : à reconfigurer à la connexion.")
        self.stdout.write(
            f"Lien (valable {settings.ACTIVATION_TOKEN_TTL_HOURS} h, une seule fois) :"
        )
        self.stdout.write(url)

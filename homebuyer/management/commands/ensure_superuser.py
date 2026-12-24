"""
Management command: python manage.py ensure_superuser

Creates (or updates) the superuser account from environment variables.
Runs automatically on every Render deploy via the Procfile release step.

Required env vars:
    DJANGO_SUPERUSER_EMAIL     — the admin's email address
    DJANGO_SUPERUSER_PASSWORD  — the admin's password

Optional env var:
    DJANGO_SUPERUSER_USERNAME  — defaults to the email address if not set

Safe to run multiple times: if the account already exists it only
updates the password, never creates a duplicate.
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Create or update the superuser from environment variables.'

    def handle(self, *args, **options):
        User = get_user_model()

        email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '').strip()
        password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')
        username = os.environ.get('DJANGO_SUPERUSER_USERNAME', '').strip() or email

        if not email:
            self.stdout.write(
                self.style.WARNING(
                    'DJANGO_SUPERUSER_EMAIL is not set — skipping superuser setup.'
                )
            )
            return

        if not password:
            raise CommandError(
                'DJANGO_SUPERUSER_PASSWORD is not set. '
                'Set it in your Render environment variables.'
            )

        # Refuse ambiguous matches rather than promoting the wrong account.
        users = User.objects.filter(email__iexact=email) | User.objects.filter(
            username__iexact=username
        )
        users = users.distinct()
        if users.count() > 1:
            raise CommandError(
                'DJANGO_SUPERUSER_EMAIL and DJANGO_SUPERUSER_USERNAME match '
                'different existing accounts. Resolve the conflict before retrying.'
            )

        user = users.first()

        if user:
            changed = False
            if not user.is_superuser:
                user.is_superuser = True
                changed = True
            if not user.is_staff:
                user.is_staff = True
                changed = True
            if not user.is_active:
                user.is_active = True
                changed = True
            if not user.check_password(password):
                user.set_password(password)
                changed = True
            if user.email != email:
                user.email = email
                changed = True
            if user.username != username:
                user.username = username
                changed = True
            if changed:
                user.save()
                self.stdout.write(
                    self.style.SUCCESS(f'Superuser "{username}" updated.')
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS(f'Superuser "{username}" already up to date.')
                )
        else:
            # Create a brand-new superuser
            User.objects.create_superuser(
                username=username,
                email=email,
                password=password,
            )
            self.stdout.write(
                self.style.SUCCESS(f'Superuser "{username}" created.')
            )

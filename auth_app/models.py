from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Stores extra contact info for a Norvel account holder."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='norvel_profile',
    )
    whatsapp_number = models.CharField(max_length=20, blank=True, default='')
    last_seen = models.DateTimeField(null=True, blank=True)

    @property
    def whatsapp_digits(self):
        digits = ''.join(ch for ch in self.whatsapp_number if ch.isdigit())
        if digits.startswith('0') and len(digits) == 11:
            digits = f'234{digits[1:]}'
        return digits

    def __str__(self):
        return f'Profile({self.user})'

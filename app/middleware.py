from datetime import timedelta
import logging

from django.utils import timezone

from auth_app.models import UserProfile

logger = logging.getLogger(__name__)


class StaffLastSeenMiddleware:
    """Record recent activity for staff/admin users to detect offline chat alerts."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            user = getattr(request, 'user', None)
            if user and user.is_authenticated and user.is_staff:
                now = timezone.now()
                profile, _ = UserProfile.objects.get_or_create(user=user)
                if not profile.last_seen or (now - profile.last_seen) >= timedelta(seconds=60):
                    UserProfile.objects.filter(pk=profile.pk).update(last_seen=now)
        except Exception:
            logger.exception('StaffLastSeenMiddleware failed')
        return self.get_response(request)

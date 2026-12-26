from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from app.emails import send_buyer_chat_reminder_email
from homebuyer.models import TourChatThread


class Command(BaseCommand):
    help = 'Send reminder emails to homebuyers who have unread admin messages awaiting reply.'

    def add_arguments(self, parser):
        parser.add_argument('--minutes', type=int, default=30, help='Minimum age in minutes of unread admin reply.')

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(minutes=options['minutes'])
        sent = 0
        for thread in TourChatThread.objects.select_related('homebuyer').prefetch_related('messages'):
            last_msg = thread.messages.last()
            if (
                last_msg
                and last_msg.is_admin_reply
                and not last_msg.is_read
                and last_msg.created_at <= cutoff
            ):
                send_buyer_chat_reminder_email(thread, last_msg.body)
                sent += 1
        self.stdout.write(self.style.SUCCESS(f'Sent {sent} chat reminder(s).'))

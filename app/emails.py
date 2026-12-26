from datetime import timedelta
import threading

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives, send_mail
from django.urls import reverse
from django.utils import timezone

from auth_app.models import UserProfile
from homebuyer.models import NewsletterSubscriber


def _dispatch_email(fn, *args, **kwargs):
    """Send SMTP emails asynchronously in production so requests never 502/timeout."""
    backend = getattr(settings, 'EMAIL_BACKEND', '')
    if 'locmem' in backend or 'console' in backend or 'dummy' in backend:
        fn(*args, **kwargs)
    else:
        threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True).start()


def _send_mail_async(subject, body, from_email, recipient_list):
    _dispatch_email(send_mail, subject, body, from_email, recipient_list, fail_silently=True)


def _send_bcc_async(subject, body, from_email, bcc):
    msg = EmailMultiAlternatives(subject, body, from_email, bcc=bcc)
    _dispatch_email(msg.send, fail_silently=True)


def _from_email():
    return getattr(settings, 'DEFAULT_FROM_EMAIL', 'Spers Properties <no-reply@norvelestates.com>')


def _admin_recipients():
    user_model = get_user_model()
    emails = list(
        user_model.objects.filter(is_active=True, is_staff=True)
        .exclude(email='')
        .values_list('email', flat=True)
    )
    fallback = getattr(settings, 'ADMIN_NOTIFICATION_EMAIL', '')
    if fallback and fallback not in emails:
        emails.append(fallback)
    return emails


def is_any_admin_online(window_minutes=5):
    """Return True if any active staff/admin user was seen within window_minutes."""
    cutoff = timezone.now() - timedelta(minutes=window_minutes)
    return UserProfile.objects.filter(
        user__is_active=True,
        user__is_staff=True,
        last_seen__gte=cutoff,
    ).exists()


def send_welcome_email(user):
    if not user.email:
        return
    name = user.get_short_name() or user.username
    subject = 'Welcome to Spers Properties'
    body = (
        f'Hello {name},\n\n'
        'Welcome to Spers Properties! Your homebuyer account is now ready.\n'
        'You can browse curated homes, book private tours, and chat directly with our advisors.\n\n'
        'Warm regards,\nSpers Properties'
    )
    _send_mail_async(subject, body, _from_email(), [user.email])


def send_subscription_confirmation(subscriber):
    subject = 'You are subscribed to Spers Properties'
    body = (
        'Thank you for subscribing to Spers Properties.\n\n'
        'You will receive email updates whenever we publish new properties and local journal stories.\n\n'
        'Warm regards,\nSpers Properties'
    )
    _send_mail_async(subject, body, _from_email(), [subscriber.email])


def notify_subscribers_new_property(property_obj):
    emails = list(
        NewsletterSubscriber.objects.filter(is_active=True).values_list('email', flat=True)
    )
    if not emails:
        return
    subject = f'New Property Listed: {property_obj.title}'
    body = (
        f'A new property is now available on Spers Properties:\n\n'
        f'{property_obj.title}\n'
        f'Location: {property_obj.location}\n'
        f'Type: {property_obj.get_property_type_display()} ({property_obj.get_listing_type_display()})\n'
        f'Price: ₦{property_obj.price:,.0f}\n\n'
        f'{property_obj.description}\n\n'
        'Visit Spers Properties to view details and book a tour.'
    )
    _send_bcc_async(subject, body, _from_email(), emails)


def notify_subscribers_new_blog(post):
    emails = list(
        NewsletterSubscriber.objects.filter(is_active=True).values_list('email', flat=True)
    )
    if not emails:
        return
    subject = f'New Spers Journal Story: {post.title}'
    body = (
        f'{post.title}\n'
        f'{post.category} · {post.read_time_minutes} min read\n\n'
        f'{post.excerpt}\n\n'
        'Read the full story on Spers Properties.'
    )
    _send_bcc_async(subject, body, _from_email(), emails)


def send_contact_inquiry_emails(inquiry):
    recipients = _admin_recipients()
    if recipients:
        admin_subject = f'New Contact Inquiry: {inquiry.topic}'
        admin_body = (
            f'You have a new contact message from {inquiry.name} ({inquiry.email}):\n\n'
            f'Topic: {inquiry.topic}\n'
            f'Message:\n{inquiry.message}\n'
        )
        _send_mail_async(admin_subject, admin_body, _from_email(), recipients)

    if inquiry.email:
        user_subject = 'We received your message — Spers Properties'
        user_body = (
            f'Hello {inquiry.name},\n\n'
            f'Thank you for contacting Spers Properties regarding "{inquiry.topic}".\n'
            'A local advisor will review your message and get back to you shortly.\n\n'
            'Warm regards,\nSpers Properties'
        )
        _send_mail_async(user_subject, user_body, _from_email(), [inquiry.email])


def send_team_credentials_email(user, raw_password, groups, request=None):
    if not user.email:
        return
    signin_path = reverse('auth_app:signin')
    signin_url = request.build_absolute_uri(signin_path) if request else signin_path
    group_names = ', '.join(g.name for g in groups) or 'None assigned yet'
    subject = 'Your Spers Properties Team Admin Account'
    body = (
        f'Hello {user.get_full_name() or user.username},\n\n'
        'A team administrator account has been created for you at Spers Properties.\n\n'
        f'Sign-in URL: {signin_url}\n'
        f'Username: {user.username}\n'
        f'Email: {user.email}\n'
        f'Temporary password: {raw_password}\n'
        f'Assigned access groups: {group_names}\n\n'
        'Please sign in and update your password from your account settings.\n\n'
        'Spers Properties'
    )
    _send_mail_async(subject, body, _from_email(), [user.email])


def send_team_permissions_email(user, groups):
    if not user.email:
        return
    group_names = ', '.join(g.name for g in groups) or 'No access groups assigned'
    perm_labels = sorted({p.name for g in groups for p in g.permissions.all()})
    perms_text = '\n'.join(f'- {label}' for label in perm_labels) or '- No specific permissions'
    subject = 'Your Spers Properties Admin Permissions Were Updated'
    body = (
        f'Hello {user.get_full_name() or user.username},\n\n'
        'Your team access permissions on Spers Properties have been updated.\n\n'
        f'Access groups: {group_names}\n'
        f'Granted permissions:\n{perms_text}\n\n'
        'Sign in to your dashboard to use your updated access.\n\n'
        'Spers Properties'
    )
    _send_mail_async(subject, body, _from_email(), [user.email])


def send_buyer_chat_reminder_email(thread, message_body, request=None):
    buyer = thread.homebuyer
    if not buyer.email:
        return
    now = timezone.now()
    if thread.last_buyer_reminder_at and (now - thread.last_buyer_reminder_at) < timedelta(minutes=15):
        return
    chat_path = f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}"
    chat_url = request.build_absolute_uri(chat_path) if request else chat_path
    preview = (message_body or 'Sent an attachment')[:200]
    subject = f'Reminder: Reply waiting on {thread.property_title}'
    body = (
        f'Hello {buyer.get_short_name() or buyer.username},\n\n'
        f'A Spers advisor sent you a message about {thread.property_title} and is waiting for your reply:\n\n'
        f'"{preview}"\n\n'
        f'Open your tour chat to reply: {chat_url}\n\n'
        'Spers Properties'
    )
    _send_mail_async(subject, body, _from_email(), [buyer.email])
    thread.last_buyer_reminder_at = now
    thread.save(update_fields=['last_buyer_reminder_at'])


def send_offline_admin_chat_alert(thread, message_body, request=None):
    if is_any_admin_online():
        return
    now = timezone.now()
    if thread.last_admin_alert_at and (now - thread.last_admin_alert_at) < timedelta(minutes=10):
        return
    recipients = _admin_recipients()
    if not recipients:
        return
    chat_path = reverse('admin:chat_detail', args=[thread.pk])
    chat_url = request.build_absolute_uri(chat_path) if request else chat_path
    buyer_name = thread.homebuyer.get_full_name() or thread.homebuyer.username
    preview = (message_body or 'Sent an attachment')[:200]
    subject = f'Awaiting Homebuyer Chat: {thread.property_title}'
    body = (
        f'A homebuyer ({buyer_name}) sent a tour chat message while no admin was online:\n\n'
        f'Property: {thread.property_title}\n'
        f'Message: "{preview}"\n\n'
        f'Reply in the admin dashboard: {chat_url}\n'
    )
    _send_mail_async(subject, body, _from_email(), recipients)
    thread.last_admin_alert_at = now
    thread.save(update_fields=['last_admin_alert_at'])

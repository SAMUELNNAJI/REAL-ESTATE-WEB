import json
from pathlib import Path
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .models import Property, SavedProperty, TourChatMessage, TourChatThread

MAX_ATTACHMENT_BYTES = 25 * 1024 * 1024  # 25 MB
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
VIDEO_EXTS = {'.mp4', '.webm', '.mov', '.m4v'}
AUDIO_EXTS = {'.mp3', '.wav', '.ogg', '.m4a'}
DOCUMENT_EXTS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.csv', '.txt', '.ppt', '.pptx', '.zip'}
ALLOWED_EXTS = IMAGE_EXTS | VIDEO_EXTS | AUDIO_EXTS | DOCUMENT_EXTS


def classify_attachment(uploaded_file):
    """Validate an uploaded chat file and return (kind, error_message)."""
    if uploaded_file is None:
        return '', ''
    if uploaded_file.size > MAX_ATTACHMENT_BYTES:
        return '', 'File size must be 25 MB or smaller.'
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_EXTS:
        return '', 'Unsupported file type. Upload an image, video, audio, or document.'
    if ext in IMAGE_EXTS:
        return 'image', ''
    if ext in VIDEO_EXTS:
        return 'video', ''
    if ext in AUDIO_EXTS:
        return 'audio', ''
    return 'document', ''


def serialize_chat_message(msg, homebuyer_user=None):
    """Serialize a TourChatMessage for JSON polling and AJAX responses."""
    if msg.is_admin_reply:
        sender_name = 'Spers Advisor'
    else:
        user = homebuyer_user or msg.sender
        sender_name = user.get_short_name() or user.username
    return {
        'id': msg.pk,
        'body': msg.body,
        'is_admin_reply': msg.is_admin_reply,
        'sender': sender_name,
        'timestamp': msg.created_at.strftime('%d %b, %I:%M %p'),
        'attachment_url': msg.attachment.url if msg.attachment else '',
        'attachment_name': msg.attachment_name or (Path(msg.attachment.name).name if msg.attachment else ''),
        'attachment_kind': msg.attachment_kind or '',
    }


def extract_message_input(request):
    """Extract (body, uploaded_file) from either multipart/form-data or JSON."""
    if request.content_type and request.content_type.startswith('application/json'):
        try:
            payload = json.loads(request.body.decode('utf-8'))
            return (payload.get('body') or '').strip(), None
        except (ValueError, UnicodeDecodeError):
            return '', None
    return (request.POST.get('body') or '').strip(), request.FILES.get('attachment')


@login_required
def dashboard(request):
    threads = list(
        TourChatThread.objects.filter(homebuyer=request.user)
        .select_related('property_ref')
        .annotate(
            unread_count=Count(
                'messages',
                filter=Q(messages__is_admin_reply=True, messages__is_read=False),
            )
        )
        .prefetch_related('messages')
    )
    scheduled_count = 0
    for thread in threads:
        msgs = list(thread.messages.all())
        thread.last_message = msgs[-1] if msgs else None
        if thread.status == TourChatThread.Status.SCHEDULED:
            scheduled_count += 1
    return render(
        request,
        'homebuyer/dashboard.html',
        {
            'threads': threads,
            'total_unread': sum(t.unread_count for t in threads),
            'scheduled_count': scheduled_count,
        },
    )


@login_required
def saved_properties(request):
    return render(
        request,
        'homebuyer/saved_properties.html',
        {
            'saved_properties': SavedProperty.objects.filter(user=request.user)
            .select_related('property_ref'),
            'saved_property_ids': set(
                SavedProperty.objects.filter(user=request.user)
                .values_list('property_ref_id', flat=True)
            ),
        },
    )


@require_POST
def toggle_saved_property(request, pk):
    return_to = request.POST.get('return_to', '')
    if not url_has_allowed_host_and_scheme(
        return_to,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return_to = reverse('homebuyer:saved_properties')

    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if not request.user.is_authenticated:
        login_url = f"{reverse('auth_app:signin')}?{urlencode({'next': return_to})}"
        if is_ajax:
            return JsonResponse({'ok': False, 'login_url': login_url}, status=401)
        return redirect(login_url)

    saved_value = request.POST.get('saved')
    if saved_value not in {'true', 'false'}:
        return JsonResponse({'ok': False, 'error': 'Invalid saved-property action.'}, status=400)

    property_obj = get_object_or_404(Property, pk=pk)
    if saved_value == 'true':
        SavedProperty.objects.get_or_create(user=request.user, property_ref=property_obj)
    else:
        SavedProperty.objects.filter(user=request.user, property_ref=property_obj).delete()

    if is_ajax:
        return JsonResponse({'ok': True, 'saved': saved_value == 'true'})
    return redirect(return_to)


@login_required
def tour_chat(request):
    thread_id = request.GET.get('thread')
    property_title = (request.GET.get('property') or '').strip()
    property_location = (request.GET.get('location') or '').strip()
    property_price = (request.GET.get('price') or '').strip()

    if thread_id:
        thread = get_object_or_404(
            TourChatThread.objects.select_related('property_ref'),
            pk=thread_id,
            homebuyer=request.user,
        )
    elif property_title:
        thread = TourChatThread.objects.select_related('property_ref').filter(
            homebuyer=request.user,
            property_title__iexact=property_title,
        ).first()
        if thread is None:
            matched_property = Property.objects.filter(title__iexact=property_title).first()
            thread = TourChatThread.objects.create(
                homebuyer=request.user,
                property_ref=matched_property,
                property_title=property_title[:180],
                property_location=(property_location or (matched_property.location if matched_property else ''))[:180],
                property_price=property_price[:80],
            )
    else:
        return redirect('homebuyer:dashboard')

    if thread.property_ref is None and thread.property_title:
        matched = Property.objects.filter(title__iexact=thread.property_title).first()
        if matched:
            thread.property_ref = matched
            thread.save(update_fields=['property_ref'])

    thread.messages.filter(is_admin_reply=True, is_read=False).update(is_read=True)

    if request.method == 'POST':
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        body, uploaded_file = extract_message_input(request)
        kind, file_error = classify_attachment(uploaded_file)

        if file_error:
            if is_ajax:
                return JsonResponse({'ok': False, 'error': file_error}, status=400)
            return redirect(f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}")

        if body or uploaded_file:
            msg = TourChatMessage.objects.create(
                thread=thread,
                sender=request.user,
                is_admin_reply=False,
                body=body,
                attachment=uploaded_file,
                attachment_name=Path(uploaded_file.name).name[:255] if uploaded_file else '',
                attachment_kind=kind,
            )
            if thread.status == TourChatThread.Status.CLOSED:
                thread.status = TourChatThread.Status.OPEN
            thread.save(update_fields=['status', 'updated_at'])
            from app.emails import send_offline_admin_chat_alert
            send_offline_admin_chat_alert(thread, body, request=request)
            if is_ajax:
                return JsonResponse({'ok': True, 'message': serialize_chat_message(msg, request.user)})
        elif is_ajax:
            return JsonResponse({'ok': False, 'error': 'Please enter a message or attach a file.'}, status=400)

        return redirect(f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}")

    other_threads = TourChatThread.objects.filter(homebuyer=request.user).exclude(pk=thread.pk)[:6]
    return render(
        request,
        'homebuyer/tour_chat.html',
        {
            'thread': thread,
            'chat_messages': thread.messages.select_related('sender'),
            'other_threads': other_threads,
        },
    )


@login_required
@require_GET
def tour_chat_messages(request, pk):
    thread = get_object_or_404(TourChatThread, pk=pk, homebuyer=request.user)
    thread.messages.filter(is_admin_reply=True, is_read=False).update(is_read=True)
    messages_data = [
        serialize_chat_message(m, request.user)
        for m in thread.messages.select_related('sender')
    ]
    return JsonResponse({
        'messages': messages_data,
        'status': thread.get_status_display(),
        'status_code': thread.status,
    })

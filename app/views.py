import json
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from app.emails import send_contact_inquiry_emails, send_subscription_confirmation
from homebuyer.models import BlogComment, BlogPost, ContactInquiry, NewsletterSubscriber, Property

BASE_DIR = settings.BASE_DIR

FRONTEND_PAGES = {
    'about',
    'blogs',
    'contact',
    'index',
    'privacy',
    'properties',
    'signin',
    'signup',
    'terms',
}
FRONTEND_ASSETS = {
    'icons.svg': BASE_DIR / 'static' / 'images' / 'icons.svg',
    'script.js': BASE_DIR / 'static' / 'js' / 'script.js',
    'style.css': BASE_DIR / 'static' / 'css' / 'style.css',
}


def home(request):
    return frontend_page(request, 'index')


def frontend_page(request, page_name):
    if page_name not in FRONTEND_PAGES:
        raise Http404
    context = {}
    if page_name in {'index', 'properties'}:
        public_properties = Property.objects.filter(
            status__in=[Property.Status.AVAILABLE, Property.Status.UNDER_OFFER]
        ).order_by('-featured', '-created_at')
        if page_name == 'index':
            context['featured_properties'] = public_properties[:6]
        else:
            context['properties'] = public_properties
    elif page_name == 'blogs':
        published_posts = BlogPost.objects.filter(published=True)
        featured_post = published_posts.filter(featured=True).first() or published_posts.first()
        context['featured_post'] = featured_post
        context['blog_posts'] = (
            published_posts.exclude(pk=featured_post.pk) if featured_post else published_posts
        )
    return render(request, f'frontend/{page_name}.html', context)


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, published=True)
    if request.method == 'POST':
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        if request.content_type and request.content_type.startswith('application/json'):
            try:
                payload = json.loads(request.body.decode('utf-8'))
            except (ValueError, UnicodeDecodeError):
                payload = {}
        else:
            payload = request.POST

        body = (payload.get('body') or '').strip()
        raw_name = (payload.get('author_name') or '').strip()
        if request.user.is_authenticated and not raw_name:
            raw_name = request.user.get_full_name() or request.user.get_short_name() or request.user.username
        author_name = (raw_name or 'Guest Reader')[:120]

        parent_id = payload.get('parent_id')
        parent_comment = None
        if parent_id:
            parent_comment = BlogComment.objects.filter(pk=parent_id, post=post).first()

        if not body:
            if is_ajax:
                return JsonResponse({'ok': False, 'error': 'Please write a comment before posting.'}, status=400)
            return redirect('blog-detail', slug=post.slug)

        comment = BlogComment.objects.create(
            post=post,
            parent=parent_comment,
            author=request.user if request.user.is_authenticated else None,
            author_name=author_name,
            body=body,
        )
        if is_ajax:
            return JsonResponse({
                'ok': True,
                'comment': {
                    'id': comment.pk,
                    'parent_id': comment.parent_id,
                    'author_name': comment.author_name,
                    'initial': comment.author_name[:1].upper(),
                    'body': comment.body,
                    'timestamp': comment.created_at.strftime('%b %d, %Y · %I:%M %p'),
                },
            })
        return redirect(f"{request.path}#comment-{comment.pk}")

    top_comments = post.comments.filter(parent__isnull=True).prefetch_related('replies')
    total_comments = post.comments.count()
    related_posts = BlogPost.objects.filter(published=True).exclude(pk=post.pk)[:3]
    return render(
        request,
        'frontend/blog_detail.html',
        {
            'post': post,
            'top_comments': top_comments,
            'total_comments': total_comments,
            'related_posts': related_posts,
        },
    )


def frontend_asset(request, asset_name):
    asset_path = FRONTEND_ASSETS.get(asset_name)
    if asset_path is None:
        raise Http404
    content_type = {
        '.css': 'text/css',
        '.js': 'application/javascript',
        '.svg': 'image/svg+xml',
    }[Path(asset_name).suffix]
    return FileResponse(asset_path.open('rb'), content_type=content_type)


def bad_request(request, exception):
    return render(request, 'errors/400.html', status=400)


def permission_denied(request, exception):
    return render(request, 'errors/403.html', status=403)


def page_not_found(request, exception):
    return render(request, 'errors/404.html', status=404)


def server_error(request):
    return render(request, 'errors/500.html', status=500)


def _parse_payload(request):
    if request.content_type and request.content_type.startswith('application/json'):
        try:
            return json.loads(request.body.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


@require_POST
def subscribe_newsletter(request):
    payload = _parse_payload(request)
    email = (payload.get('email') or '').strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({'ok': False, 'message': 'Please enter a valid email address.'}, status=400)

    subscriber, created = NewsletterSubscriber.objects.get_or_create(
        email=email,
        defaults={'is_active': True},
    )
    if not created and not subscriber.is_active:
        subscriber.is_active = True
        subscriber.save(update_fields=['is_active'])
        created = True

    if created:
        send_subscription_confirmation(subscriber)
        return JsonResponse({'ok': True, 'message': 'Subscribed! You will now receive new property and blog updates.'})
    return JsonResponse({'ok': True, 'message': 'You are already subscribed to Norvel Estates updates.'})


@require_POST
def submit_contact(request):
    payload = _parse_payload(request)
    name = (payload.get('name') or '').strip()
    email = (payload.get('email') or '').strip()
    topic = (payload.get('topic') or '').strip() or 'General inquiry'
    message = (payload.get('message') or '').strip()

    if not name or not email or not message:
        return JsonResponse({'ok': False, 'message': 'Please fill in your name, email, and message.'}, status=400)
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({'ok': False, 'message': 'Please enter a valid email address.'}, status=400)

    inquiry = ContactInquiry.objects.create(
        name=name[:150],
        email=email,
        topic=topic[:120],
        message=message,
    )
    send_contact_inquiry_emails(inquiry)
    return JsonResponse({'ok': True, 'message': 'Thank you! Your message has been sent to our team.'})

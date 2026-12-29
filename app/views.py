import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Count
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from app.emails import send_contact_inquiry_emails, send_subscription_confirmation
from app.seo import build_seo_context
from homebuyer.models import (
    BlogComment,
    BlogPost,
    ContactInquiry,
    NewsletterSubscriber,
    Property,
    PropertyVideo,
    SavedProperty,
)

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
    'brand-logo.png': BASE_DIR / 'static' / 'images' / 'spers-properties-logo.png',
    'brand-mark.png': BASE_DIR / 'static' / 'images' / 'spers-properties-mark.png',
    'favicon.ico': BASE_DIR / 'static' / 'images' / 'spers-properties-favicon.ico',
    'favicon.png': BASE_DIR / 'static' / 'images' / 'spers-properties-favicon.png',
    'icons.svg': BASE_DIR / 'static' / 'images' / 'icons.svg',
    'page-loader.css': BASE_DIR / 'static' / 'css' / 'page_loader.css',
    'page-loader.js': BASE_DIR / 'static' / 'js' / 'page_loader.js',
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
        context['saved_property_ids'] = (
            set(
                SavedProperty.objects.filter(user=request.user)
                .values_list('property_ref_id', flat=True)
            )
            if request.user.is_authenticated
            else set()
        )
        public_properties = Property.objects.filter(
            status__in=[Property.Status.AVAILABLE, Property.Status.UNDER_OFFER]
        ).order_by('-featured', '-created_at')
        context['property_locations'] = (
            public_properties.order_by('location')
            .values_list('location', flat=True)
            .distinct()
        )
        context['property_types'] = Property.PropertyType.choices
        if page_name == 'index':
            context['featured_properties'] = public_properties[:6]
            published_videos = list(
                PropertyVideo.objects.filter(published=True).select_related('property_ref')
            )
            context['property_videos'] = published_videos
            tour_chat_base = reverse('homebuyer:tour_chat')
            if published_videos:
                video_slides = []
                for item in published_videos:
                    vid_url = item.get_video_url()
                    if not vid_url:
                        continue
                    prop = item.property_ref
                    loc = item.location or (prop.location if prop else '')
                    params = {'property': prop.title if prop else item.title}
                    if loc:
                        params['location'] = loc
                    if prop and prop.price is not None:
                        params['price'] = f'₦{int(prop.price):,}'
                    video_slides.append({
                        'id': str(item.pk),
                        'title': item.title,
                        'location': loc,
                        'caption': item.caption,
                        'video_url': vid_url,
                        'poster_url': item.get_poster_url(),
                        'chat_url': f'{tour_chat_base}?{urlencode(params)}',
                    })
            else:
                sample_videos = [
                    (
                        'https://cdn.coverr.co/videos/coverr-villa-with-a-swimming-pool-6618/720p.mp4',
                        'https://cdn.coverr.co/videos/coverr-villa-with-a-swimming-pool-6618/thumbnail?width=1920',
                    ),
                    (
                        'https://cdn.coverr.co/videos/coverr-modern-living-room-5377/720p.mp4',
                        'https://cdn.coverr.co/videos/coverr-modern-living-room-5377/thumbnail?width=1920',
                    ),
                    (
                        'https://cdn.coverr.co/videos/coverr-luxury-home-exterior-4520/720p.mp4',
                        'https://cdn.coverr.co/videos/coverr-luxury-home-exterior-4520/thumbnail?width=1920',
                    ),
                ]
                fallback_props = list(public_properties[:3])
                video_slides = []
                if fallback_props:
                    for idx, prop in enumerate(fallback_props):
                        vid_url, thumb_url = sample_videos[idx % len(sample_videos)]
                        params = {
                            'property': prop.title,
                            'location': prop.location,
                            'price': f'₦{int(prop.price):,}',
                        }
                        video_slides.append({
                            'id': f'prop-{prop.pk}',
                            'title': prop.title,
                            'location': prop.location,
                            'caption': (prop.description[:140] + '…') if len(prop.description) > 140 else prop.description,
                            'video_url': vid_url,
                            'poster_url': prop.image.url if prop.image else thumb_url,
                            'chat_url': f'{tour_chat_base}?{urlencode(params)}',
                        })
                else:
                    vid_url, thumb_url = sample_videos[0]
                    params = {'property': 'Signature Residence Walkthrough', 'location': 'Old GRA, Port Harcourt'}
                    video_slides.append({
                        'id': 'sample-1',
                        'title': 'Signature Residence Walkthrough',
                        'location': 'Old GRA, Port Harcourt',
                        'caption': 'Explore private residences and chat directly with an admin adviser about any home you like.',
                        'video_url': vid_url,
                        'poster_url': thumb_url,
                        'chat_url': f'{tour_chat_base}?{urlencode(params)}',
                    })
            shared_video_id = request.GET.get('video', '').strip()
            if shared_video_id and len(video_slides) > 1:
                for idx, slide in enumerate(video_slides):
                    if slide['id'] == shared_video_id:
                        video_slides.insert(0, video_slides.pop(idx))
                        break
            context['shared_video_id'] = shared_video_id
            context['video_slides'] = video_slides
            category_titles = {
                Property.PropertyType.HOUSE: ('Houses', 'Villas, duplexes and family homes'),
                Property.PropertyType.APARTMENT: ('Apartments', 'Flats, apartments and penthouses'),
                Property.PropertyType.LAND: ('Land', 'Plots for homes and development'),
                Property.PropertyType.COMMERCIAL: ('Commercial', 'Offices, retail and business spaces'),
            }
            category_counts = {
                item['property_type']: item['home_count']
                for item in public_properties.order_by().values('property_type').annotate(
                    home_count=Count('pk')
                )
            }
            context['property_categories'] = [
                {
                    'value': property_type,
                    'title': category_titles[property_type][0],
                    'description': category_titles[property_type][1],
                    'count': category_counts[property_type],
                }
                for property_type, _label in Property.PropertyType.choices
                if category_counts.get(property_type)
            ]
            destination_counts = (
                public_properties.order_by()
                .values('location')
                .annotate(home_count=Count('pk'))
                .order_by('-home_count', 'location')
            )
            context['property_destinations'] = [
                {
                    'location': item['location'],
                    'name': item['location'].split(',', 1)[0].strip(),
                    'region': item['location'].split(',', 1)[1].strip()
                    if ',' in item['location'] else '',
                    'home_count': item['home_count'],
                }
                for item in destination_counts[:5]
                if item['location'].strip()
            ]
        else:
            listing_type = request.GET.get('listing_type', '').strip()
            location = request.GET.get('location', '').strip()
            property_type = request.GET.get('property_type', '').strip()
            search_parameters = ('listing_type', 'location', 'property_type', 'min_price', 'max_price')
            context['has_property_search'] = any(
                request.GET.get(parameter, '').strip() for parameter in search_parameters
            )
            if listing_type in Property.ListingType.values:
                public_properties = public_properties.filter(listing_type=listing_type)
            if location:
                public_properties = public_properties.filter(location__iexact=location)
            if property_type in Property.PropertyType.values:
                public_properties = public_properties.filter(property_type=property_type)
            for parameter, lookup in (
                ('min_price', 'price__gte'),
                ('max_price', 'price__lte'),
            ):
                raw_price = request.GET.get(parameter, '').strip()
                if raw_price:
                    if not raw_price.isdigit() and not re.fullmatch(r'\d{1,3}(?:,\d{3})+', raw_price):
                        continue
                    try:
                        price = Decimal(raw_price.replace(',', ''))
                    except InvalidOperation:
                        continue
                    if price.is_finite() and price >= 0:
                        public_properties = public_properties.filter(**{lookup: price})
            context['search_had_no_results'] = (
                context['has_property_search'] and not public_properties.exists()
            )
            if context['search_had_no_results']:
                suggestions = Property.objects.filter(
                    status__in=[Property.Status.AVAILABLE, Property.Status.UNDER_OFFER]
                ).order_by('-featured', '-created_at')
                if location:
                    suggestions = suggestions.filter(location__iexact=location)
                context['suggested_properties'] = suggestions[:6]
                context['suggestion_location'] = location
            context['properties'] = public_properties
    elif page_name == 'blogs':
        published_posts = BlogPost.objects.filter(published=True)
        featured_post = published_posts.filter(featured=True).first() or published_posts.first()
        context['featured_post'] = featured_post
        context['blog_posts'] = (
            published_posts.exclude(pk=featured_post.pk) if featured_post else published_posts
        )
    if page_name == 'index':
        extra_schemas = []
        is_shared_video = bool(context.get('shared_video_id') and context.get('video_slides'))
        lead_video = context['video_slides'][0] if is_shared_video else None
        if lead_video:
            extra_schemas.append({
                '@type': 'VideoObject',
                'name': lead_video['title'],
                'description': lead_video.get('caption') or lead_video['title'],
                'contentUrl': lead_video['video_url'],
                'thumbnailUrl': lead_video.get('poster_url') or request.build_absolute_uri('/brand-logo.png'),
            })
        featured_img = next(
            (prop.image.url for prop in context.get('featured_properties', []) if prop.image),
            None,
        )
        context['seo'] = build_seo_context(
            request,
            'index',
            title=f"{lead_video['title']} | Video Tour | Spers Properties" if lead_video else None,
            description=lead_video.get('caption') if lead_video else None,
            image_url=(lead_video.get('poster_url') or featured_img) if lead_video else featured_img,
            video_url=lead_video.get('video_url') if lead_video else None,
            canonical_path=f"/?video={context['shared_video_id']}" if lead_video else '/',
            extra_schemas=extra_schemas,
        )
    elif page_name == 'properties':
        props_list = list(context.get('properties', []))[:12]
        prop_img = next((prop.image.url for prop in props_list if prop.image), None)
        item_list = {
            '@type': 'ItemList',
            'name': 'Properties in Port Harcourt',
            'numberOfItems': len(props_list),
            'itemListElement': [
                {
                    '@type': 'ListItem',
                    'position': idx + 1,
                    'name': prop.title,
                    'url': request.build_absolute_uri('/properties.html'),
                }
                for idx, prop in enumerate(props_list)
            ],
        }
        context['seo'] = build_seo_context(
            request,
            'properties',
            image_url=prop_img,
            extra_schemas=[item_list],
        )
    elif page_name == 'blogs':
        featured_post = context.get('featured_post')
        blog_img = featured_post.cover_image.url if featured_post and featured_post.cover_image else None
        context['seo'] = build_seo_context(request, 'blogs', image_url=blog_img)
    else:
        context['seo'] = build_seo_context(request, page_name)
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
    article_schema = {
        '@type': 'BlogPosting',
        'headline': post.title,
        'description': post.excerpt,
        'datePublished': post.created_at.isoformat(),
        'dateModified': post.updated_at.isoformat(),
        'author': {'@type': 'Person', 'name': post.author_name},
        'publisher': {'@type': 'Organization', 'name': 'Spers Properties'},
        'mainEntityOfPage': request.build_absolute_uri(request.path),
    }
    if post.cover_image:
        article_schema['image'] = request.build_absolute_uri(post.cover_image.url)
    seo = build_seo_context(
        request,
        'blogs',
        title=f'{post.title} | Spers Journal',
        description=post.excerpt,
        keywords=f'{post.category}, {post.title}, Port Harcourt real estate, Spers Properties',
        image_url=post.cover_image.url if post.cover_image else None,
        og_type='article',
        canonical_path=request.path,
        extra_schemas=[article_schema],
    )
    return render(
        request,
        'frontend/blog_detail.html',
        {
            'post': post,
            'top_comments': top_comments,
            'total_comments': total_comments,
            'related_posts': related_posts,
            'seo': seo,
        },
    )


def frontend_asset(request, asset_name):
    asset_path = FRONTEND_ASSETS.get(asset_name)
    if asset_path is None:
        raise Http404
    content_type = {
        '.css': 'text/css',
        '.ico': 'image/vnd.microsoft.icon',
        '.js': 'application/javascript',
        '.png': 'image/png',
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
    return JsonResponse({'ok': True, 'message': 'You are already subscribed to Spers Properties updates.'})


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

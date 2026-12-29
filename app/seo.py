import json
from xml.sax.saxutils import escape

from django.http import HttpResponse
from django.urls import reverse

from homebuyer.models import BlogPost, Property

SITE_NAME = 'Spers Properties'
DEFAULT_OG_IMAGE_PATH = '/brand-logo.png'
DEFAULT_KEYWORDS = (
    'Spers Properties, Port Harcourt real estate, Rivers State homes, '
    'Old GRA houses for sale, Woji properties, Peter Odili Road apartments, '
    'luxury homes Port Harcourt, buy house Port Harcourt, rent apartment Rivers State'
)

PAGE_SEO = {
    'index': {
        'title': 'Spers Properties | Luxury Homes & Real Estate in Port Harcourt, Rivers State',
        'description': (
            'Discover verified houses, stand-alone apartments, estates, land, and commercial '
            'properties for sale and rent across Old GRA, Woji, Peter Odili Road, and Port Harcourt.'
        ),
        'keywords': DEFAULT_KEYWORDS,
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/',
    },
    'properties': {
        'title': 'Properties for Sale & Rent in Port Harcourt | Spers Properties',
        'description': (
            'Browse verified homes, villas, off-estate houses, estates, stand-alone apartments, '
            'land, and commercial spaces across Port Harcourt and Rivers State.'
        ),
        'keywords': (
            'Port Harcourt properties for sale, houses for rent in Old GRA, Woji real estate, '
            'Peter Odili Road homes, Rivers State land, Spers Properties'
        ),
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/properties.html',
    },
    'about': {
        'title': 'About Spers Properties | Trusted Port Harcourt Real Estate Advisers',
        'description': (
            'Learn how Spers Properties inspects every home, verifies property titles, and '
            'guides buyers and renters across Port Harcourt and Rivers State.'
        ),
        'keywords': 'About Spers Properties, Port Harcourt property advisers, verified real estate Rivers State',
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/about.html',
    },
    'blogs': {
        'title': 'Real Estate Journal & Neighbourhood Guides | Spers Properties',
        'description': (
            'Read local home-buying advice, neighbourhood guides for Old GRA, Woji, and Peter Odili, '
            'and practical property tips from Spers Properties.'
        ),
        'keywords': 'Port Harcourt neighbourhood guide, Old GRA living, Woji real estate blog, Spers Journal',
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/blogs.html',
    },
    'contact': {
        'title': 'Contact Spers Properties | Book a Viewing in Port Harcourt',
        'description': (
            'Get in touch with a Spers Properties adviser to schedule a private viewing, '
            'request a live video walkthrough, or ask about homes in Port Harcourt.'
        ),
        'keywords': 'Contact Spers Properties, book house viewing Port Harcourt, Rivers State property agent',
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/contact.html',
    },
    'privacy': {
        'title': 'Privacy Policy | Spers Properties',
        'description': 'Read the Spers Properties privacy policy for our Port Harcourt real estate platform.',
        'keywords': 'Spers Properties privacy policy',
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/privacy.html',
    },
    'terms': {
        'title': 'Terms and Conditions | Spers Properties',
        'description': 'Read the terms and conditions for using the Spers Properties website.',
        'keywords': 'Spers Properties terms and conditions',
        'robots': 'index, follow',
        'og_type': 'website',
        'canonical_path': '/terms.html',
    },
    'signin': {
        'title': 'Sign In | Spers Properties',
        'description': 'Sign in to your Spers Properties account to manage saved homes and tour chats.',
        'keywords': 'Spers Properties sign in',
        'robots': 'noindex, follow',
        'og_type': 'website',
        'canonical_path': '/signin.html',
    },
    'signup': {
        'title': 'Create Account | Spers Properties',
        'description': 'Create a Spers Properties account for your Port Harcourt home search.',
        'keywords': 'Spers Properties create account',
        'robots': 'noindex, follow',
        'og_type': 'website',
        'canonical_path': '/signup.html',
    },
}


def _abs_url(request, path_or_url):
    if not path_or_url:
        return request.build_absolute_uri('/')
    if path_or_url.startswith(('http://', 'https://')):
        return path_or_url
    if not path_or_url.startswith('/'):
        path_or_url = f'/{path_or_url}'
    return request.build_absolute_uri(path_or_url)


def build_seo_context(
    request,
    page_name='index',
    *,
    title=None,
    description=None,
    keywords=None,
    image_url=None,
    video_url=None,
    og_type=None,
    robots=None,
    canonical_path=None,
    extra_schemas=None,
):
    preset = PAGE_SEO.get(page_name, PAGE_SEO['index'])
    resolved_title = title or preset['title']
    resolved_description = (description or preset['description']).strip()
    resolved_keywords = keywords or preset.get('keywords', DEFAULT_KEYWORDS)
    resolved_robots = robots or preset.get('robots', 'index, follow')
    resolved_og_type = og_type or preset.get('og_type', 'website')
    resolved_canonical = _abs_url(request, canonical_path or preset.get('canonical_path') or request.path)
    resolved_image = _abs_url(request, image_url or DEFAULT_OG_IMAGE_PATH)
    resolved_video = _abs_url(request, video_url) if video_url else ''
    lower_img = resolved_image.lower().split('?', 1)[0]
    if lower_img.endswith('.png'):
        image_type = 'image/png'
    elif lower_img.endswith('.webp'):
        image_type = 'image/webp'
    else:
        image_type = 'image/jpeg'
    is_default_logo = resolved_image.endswith(DEFAULT_OG_IMAGE_PATH)
    image_width = '1409' if is_default_logo else '1200'
    image_height = '849' if is_default_logo else '630'
    site_url = _abs_url(request, '/')

    graph = [
        {
            '@type': 'RealEstateAgent',
            '@id': f'{site_url}#organization',
            'name': SITE_NAME,
            'url': site_url,
            'logo': _abs_url(request, DEFAULT_OG_IMAGE_PATH),
            'image': _abs_url(request, DEFAULT_OG_IMAGE_PATH),
            'areaServed': {
                '@type': 'City',
                'name': 'Port Harcourt',
                'containedInPlace': {
                    '@type': 'State',
                    'name': 'Rivers State, Nigeria',
                },
            },
            'address': {
                '@type': 'PostalAddress',
                'addressLocality': 'Port Harcourt',
                'addressRegion': 'Rivers State',
                'addressCountry': 'NG',
            },
        },
        {
            '@type': 'WebSite',
            '@id': f'{site_url}#website',
            'url': site_url,
            'name': SITE_NAME,
            'publisher': {'@id': f'{site_url}#organization'},
            'potentialAction': {
                '@type': 'SearchAction',
                'target': f'{_abs_url(request, "/properties.html")}?location={{search_term_string}}',
                'query-input': 'required name=search_term_string',
            },
        },
    ]

    if page_name != 'index':
        graph.append({
            '@type': 'BreadcrumbList',
            'itemListElement': [
                {
                    '@type': 'ListItem',
                    'position': 1,
                    'name': 'Home',
                    'item': site_url,
                },
                {
                    '@type': 'ListItem',
                    'position': 2,
                    'name': resolved_title.split('|', 1)[0].strip(),
                    'item': resolved_canonical,
                },
            ],
        })

    if extra_schemas:
        graph.extend(extra_schemas)

    structured_data = {
        '@context': 'https://schema.org',
        '@graph': graph,
    }
    structured_data_json = json.dumps(structured_data, ensure_ascii=False).replace('</', '<\\/')

    return {
        'site_name': SITE_NAME,
        'title': resolved_title,
        'description': resolved_description,
        'keywords': resolved_keywords,
        'robots': resolved_robots,
        'og_type': resolved_og_type,
        'canonical_url': resolved_canonical,
        'image_url': resolved_image,
        'image_type': image_type,
        'image_width': image_width,
        'image_height': image_height,
        'video_url': resolved_video,
        'structured_data_json': structured_data_json,
    }


def seo_context(request):
    path = request.path.strip('/').lower()
    if not path or path == 'index.html':
        page_name = 'index'
    elif path.endswith('.html'):
        page_name = path[:-5]
    elif path.startswith('auth/signin'):
        page_name = 'signin'
    elif path.startswith('auth/signup'):
        page_name = 'signup'
    else:
        page_name = 'index'
    return {'seo': build_seo_context(request, page_name)}


def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse('sitemap-xml'))
    lines = [
        'User-agent: *',
        'Allow: /',
        'Disallow: /admin/',
        'Disallow: /auth/',
        'Disallow: /homebuyer/',
        f'Sitemap: {sitemap_url}',
    ]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


def sitemap_xml(request):
    static_entries = [
        ('/', 'daily', '1.0'),
        ('/properties.html', 'daily', '0.9'),
        ('/about.html', 'monthly', '0.7'),
        ('/blogs.html', 'daily', '0.8'),
        ('/contact.html', 'monthly', '0.7'),
        ('/privacy.html', 'yearly', '0.3'),
        ('/terms.html', 'yearly', '0.3'),
    ]
    url_nodes = []
    for path, changefreq, priority in static_entries:
        loc = escape(request.build_absolute_uri(path))
        url_nodes.append(
            f'  <url><loc>{loc}</loc><changefreq>{changefreq}</changefreq><priority>{priority}</priority></url>'
        )

    for post in BlogPost.objects.filter(published=True).order_by('-updated_at'):
        loc = escape(request.build_absolute_uri(reverse('blog-detail', args=[post.slug])))
        lastmod = post.updated_at.strftime('%Y-%m-%d')
        url_nodes.append(
            f'  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq><priority>0.75</priority></url>'
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + '\n'.join(url_nodes)
        + '\n</urlset>\n'
    )
    return HttpResponse(xml, content_type='application/xml; charset=utf-8')

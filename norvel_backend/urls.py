"""
URL configuration for norvel_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from app import seo as app_seo
from app import views as app_views
from auth_app.views import SignInView, sign_up

urlpatterns = [
    path('admin/', include(('app.admin_urls', 'admin'), namespace='admin')),
    path('robots.txt', app_seo.robots_txt, name='robots-txt'),
    path('sitemap.xml', app_seo.sitemap_xml, name='sitemap-xml'),
    path('', app_views.home, name='home'),
    path('brand-logo.png', app_views.frontend_asset, {'asset_name': 'brand-logo.png'}),
    path('brand-mark.png', app_views.frontend_asset, {'asset_name': 'brand-mark.png'}),
    path('favicon.ico', app_views.frontend_asset, {'asset_name': 'favicon.ico'}),
    path('favicon.png', app_views.frontend_asset, {'asset_name': 'favicon.png'}),
    path('page-loader.css', app_views.frontend_asset, {'asset_name': 'page-loader.css'}),
    path('page-loader.js', app_views.frontend_asset, {'asset_name': 'page-loader.js'}),
    path('style.css', app_views.frontend_asset, {'asset_name': 'style.css'}),
    path('script.js', app_views.frontend_asset, {'asset_name': 'script.js'}),
    path('icons.svg', app_views.frontend_asset, {'asset_name': 'icons.svg'}),
    path('signin.html', SignInView.as_view(), name='public-signin'),
    path('signup.html', sign_up, name='public-signup'),
    path('auth/', include('auth_app.urls')),
    path('homebuyer/', include('homebuyer.urls')),
    path('subscribe/', app_views.subscribe_newsletter, name='subscribe'),
    path('contact/', app_views.submit_contact, name='contact-submit'),
    path('blog/<slug:slug>/', app_views.blog_detail, name='blog-detail'),
    path('<str:page_name>.html', app_views.frontend_page, name='frontend-page'),
]

# Serve uploaded media files in development (DEBUG=True).
# In production, serve /media/ from your storage backend or web server.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler400 = 'app.views.bad_request'
handler403 = 'app.views.permission_denied'
handler404 = 'app.views.page_not_found'
handler500 = 'app.views.server_error'

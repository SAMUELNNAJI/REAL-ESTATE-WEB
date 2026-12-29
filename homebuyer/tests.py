import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core import mail
from django.core.management import call_command, CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    BlogComment,
    BlogPost,
    ContactInquiry,
    NewsletterSubscriber,
    Property,
    PropertyVideo,
    SavedProperty,
    TourChatMessage,
    TourChatThread,
)


class EnsureSuperuserCommandTests(TestCase):
    @patch.dict(
        'os.environ',
        {
            'DJANGO_SUPERUSER_EMAIL': 'admin@example.com',
            'DJANGO_SUPERUSER_PASSWORD': 'Secure-Admin-Password-42!',
            'DJANGO_SUPERUSER_USERNAME': '',
        },
    )
    def test_creates_superuser_from_environment(self):
        call_command('ensure_superuser')

        admin = get_user_model().objects.get(email='admin@example.com')
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_staff)
        self.assertEqual(admin.username, 'admin@example.com')
        self.assertTrue(admin.check_password('Secure-Admin-Password-42!'))

    @patch.dict(
        'os.environ',
        {
            'DJANGO_SUPERUSER_EMAIL': 'admin@example.com',
            'DJANGO_SUPERUSER_PASSWORD': 'Secure-Admin-Password-42!',
            'DJANGO_SUPERUSER_USERNAME': 'norvel-admin',
        },
    )
    def test_refuses_to_promote_when_email_and_username_match_different_users(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username='email-owner',
            email='admin@example.com',
            password='Existing-Password-42!',
        )
        user_model.objects.create_user(
            username='norvel-admin',
            email='other@example.com',
            password='Existing-Password-43!',
        )

        with self.assertRaises(CommandError):
            call_command('ensure_superuser')

        self.assertFalse(user_model.objects.get(username='email-owner').is_superuser)
        self.assertFalse(user_model.objects.get(username='norvel-admin').is_superuser)

    @patch.dict(
        'os.environ',
        {
            'DJANGO_SUPERUSER_EMAIL': 'admin@example.com',
            'DJANGO_SUPERUSER_PASSWORD': '',
            'DJANGO_SUPERUSER_USERNAME': '',
        },
    )
    def test_requires_password_when_email_is_configured(self):
        with self.assertRaises(CommandError):
            call_command('ensure_superuser')


class TourChatAndNavTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.homebuyer = user_model.objects.create_user(
            username='buyer@example.com',
            email='buyer@example.com',
            first_name='Ada',
            password='Buyer-Password-123!',
        )
        self.admin_user = user_model.objects.create_user(
            username='admin-agent',
            email='admin@norvel.test',
            first_name='Chidi',
            password='Admin-Password-123!',
            is_staff=True,
            is_superuser=True,
        )
        self.property = Property.objects.create(
            title='Rumueprikom Villa',
            address='10 Old GRA Road',
            location='Old GRA, Port Harcourt',
            price='685000000',
        )

    def test_book_tour_requires_login(self):
        url = f"{reverse('homebuyer:tour_chat')}?property=Rumueprikom+Villa"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('auth_app:signin'), response.url)

    def test_homebuyer_can_chat_with_admin_about_property(self):
        self.client.force_login(self.homebuyer)
        chat_url = (
            f"{reverse('homebuyer:tour_chat')}"
            "?property=Rumueprikom+Villa&location=Old+GRA%2C+Port+Harcourt&price=%E2%82%A6685%2C000%2C000"
        )
        response = self.client.get(chat_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rumueprikom Villa')

        thread = TourChatThread.objects.get(homebuyer=self.homebuyer, property_title='Rumueprikom Villa')
        self.assertEqual(thread.property_ref, self.property)

        post_resp = self.client.post(
            f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}",
            {'body': 'Hello, can I tour this Friday at 11 AM?'},
        )
        self.assertEqual(post_resp.status_code, 302)
        self.assertEqual(thread.messages.count(), 1)
        self.assertFalse(thread.messages.first().is_admin_reply)

        # Admin views inbox and replies
        self.client.force_login(self.admin_user)
        inbox_resp = self.client.get(reverse('admin:chat_list'))
        self.assertEqual(inbox_resp.status_code, 200)
        self.assertContains(inbox_resp, 'Rumueprikom Villa')

        detail_url = reverse('admin:chat_detail', args=[thread.pk])
        reply_resp = self.client.post(detail_url, {'body': 'Yes, Friday at 11 AM is confirmed!'})
        self.assertEqual(reply_resp.status_code, 302)
        self.assertEqual(TourChatMessage.objects.filter(thread=thread, is_admin_reply=True).count(), 1)

        # Homebuyer sees reply on dashboard & chat polling endpoint
        self.client.force_login(self.homebuyer)
        dash_resp = self.client.get(reverse('homebuyer:dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'Yes, Friday at 11 AM is confirmed!')

        poll_resp = self.client.get(reverse('homebuyer:tour_chat_messages', args=[thread.pk]))
        self.assertEqual(poll_resp.status_code, 200)
        self.assertEqual(len(poll_resp.json()['messages']), 2)

    def test_homebuyer_can_save_and_remove_properties(self):
        self.client.force_login(self.homebuyer)
        properties_url = '/properties.html'
        save_url = reverse('homebuyer:toggle_saved_property', args=[self.property.pk])

        listing_response = self.client.get(properties_url)
        self.assertContains(listing_response, f'action="{save_url}"')
        self.assertContains(listing_response, 'aria-pressed="false"')

        save_response = self.client.post(
            save_url,
            {'saved': 'true', 'return_to': properties_url},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(save_response.status_code, 200)
        self.assertEqual(save_response.json(), {'ok': True, 'saved': True})
        self.assertTrue(
            SavedProperty.objects.filter(user=self.homebuyer, property_ref=self.property).exists()
        )

        saved_response = self.client.get(reverse('homebuyer:saved_properties'))
        self.assertContains(saved_response, self.property.title)
        self.assertContains(saved_response, 'aria-pressed="true"')
        self.assertContains(saved_response, 'class="topbar"', html=False)
        self.assertContains(saved_response, 'Client Portal / Saved Homes')

        other_buyer = get_user_model().objects.create_user(
            username='other-buyer@example.com',
            email='other-buyer@example.com',
            password='Buyer-Password-456!',
        )
        self.client.force_login(other_buyer)
        other_saved_response = self.client.get(reverse('homebuyer:saved_properties'))
        self.assertNotContains(other_saved_response, self.property.title)

        self.client.force_login(self.homebuyer)
        remove_response = self.client.post(
            save_url,
            {'saved': 'false', 'return_to': reverse('homebuyer:saved_properties')},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(remove_response.status_code, 200)
        self.assertEqual(remove_response.json(), {'ok': True, 'saved': False})
        self.assertFalse(
            SavedProperty.objects.filter(user=self.homebuyer, property_ref=self.property).exists()
        )
        self.assertContains(
            self.client.get(reverse('homebuyer:saved_properties')),
            'Your shortlist is ready when you are.',
        )

    def test_guest_save_redirects_to_signin_and_rejects_invalid_action(self):
        save_url = reverse('homebuyer:toggle_saved_property', args=[self.property.pk])
        response = self.client.post(
            save_url,
            {'saved': 'true', 'return_to': '/properties.html'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['login_url'], f"{reverse('auth_app:signin')}?next=%2Fproperties.html")

        self.client.force_login(self.homebuyer)
        invalid_response = self.client.post(
            save_url,
            {'saved': 'toggle', 'return_to': '/properties.html'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(invalid_response.status_code, 400)
        self.assertFalse(SavedProperty.objects.exists())

    def test_signin_button_turns_to_dashboard_when_authenticated(self):
        # Logged out -> Sign In
        anon_resp = self.client.get('/')
        self.assertContains(anon_resp, '<span>Sign In</span>')
        self.assertNotContains(anon_resp, '<span>Dashboard</span>')

        # Homebuyer -> Dashboard pointing to /homebuyer/
        self.client.force_login(self.homebuyer)
        buyer_resp = self.client.get('/')
        self.assertContains(buyer_resp, '<span>Dashboard</span>')
        self.assertContains(buyer_resp, f'href="{reverse("homebuyer:dashboard")}"')

        # Staff/Admin -> Dashboard pointing to /admin/
        self.client.force_login(self.admin_user)
        admin_resp = self.client.get('/properties.html')
        self.assertContains(admin_resp, '<span>Dashboard</span>')
        self.assertContains(admin_resp, f'href="{reverse("admin:index")}"')

    def test_guest_property_actions_render_signin_signup_prompt(self):
        home_response = self.client.get('/')
        self.assertContains(home_response, 'data-authenticated="false"')
        self.assertContains(home_response, 'data-auth-signup')
        self.assertContains(home_response, 'data-auth-signin')
        self.assertContains(home_response, 'class="book-tour-link"')
        self.assertContains(home_response, 'data-book-tour')

        properties_response = self.client.get('/properties.html')
        self.assertContains(properties_response, 'data-auth-modal')
        self.assertContains(properties_response, 'data-authenticated="false"')

    def test_ajax_chat_uploads_for_images_videos_and_documents(self):
        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                self.client.force_login(self.homebuyer)
                thread = TourChatThread.objects.create(
                    homebuyer=self.homebuyer,
                    property_ref=self.property,
                    property_title='Rumueprikom Villa',
                )
                # Homebuyer uploads an image via AJAX
                image_file = SimpleUploadedFile('floorplan.png', b'\x89PNG\r\n\x1a\n', content_type='image/png')
                img_resp = self.client.post(
                    f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}",
                    {'body': 'Here is the plot image', 'attachment': image_file},
                    HTTP_X_REQUESTED_WITH='XMLHttpRequest',
                )
                self.assertEqual(img_resp.status_code, 200)
                img_data = img_resp.json()
                self.assertTrue(img_data['ok'])
                self.assertEqual(img_data['message']['attachment_kind'], 'image')
                self.assertEqual(img_data['message']['attachment_name'], 'floorplan.png')

                # Reject unsupported executable file
                bad_file = SimpleUploadedFile('script.exe', b'MZ', content_type='application/octet-stream')
                bad_resp = self.client.post(
                    f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}",
                    {'body': '', 'attachment': bad_file},
                    HTTP_X_REQUESTED_WITH='XMLHttpRequest',
                )
                self.assertEqual(bad_resp.status_code, 400)
                self.assertFalse(bad_resp.json()['ok'])

                # Admin uploads a video and a PDF document via AJAX
                self.client.force_login(self.admin_user)
                video_file = SimpleUploadedFile('walkthrough.mp4', b'fake-mp4', content_type='video/mp4')
                vid_resp = self.client.post(
                    reverse('admin:chat_detail', args=[thread.pk]),
                    {'body': 'Video walkthrough attached', 'attachment': video_file},
                    HTTP_X_REQUESTED_WITH='XMLHttpRequest',
                )
                self.assertEqual(vid_resp.status_code, 200)
                self.assertEqual(vid_resp.json()['message']['attachment_kind'], 'video')

                doc_file = SimpleUploadedFile('brochure.pdf', b'%PDF-1.4', content_type='application/pdf')
                doc_resp = self.client.post(
                    reverse('admin:chat_detail', args=[thread.pk]),
                    {'body': '', 'attachment': doc_file},
                    HTTP_X_REQUESTED_WITH='XMLHttpRequest',
                )
                self.assertEqual(doc_resp.status_code, 200)
                self.assertEqual(doc_resp.json()['message']['attachment_kind'], 'document')
                self.assertEqual(thread.messages.count(), 3)

    def test_admin_created_property_shows_on_home_and_properties_page(self):
        self.client.force_login(self.admin_user)
        resp = self.client.post(
            reverse('admin:property_create'),
            {
                'title': 'Admin Live Mansion',
                'address': '101 Tombia Extension',
                'location': 'GRA Phase 2, Port Harcourt',
                'property_type': Property.PropertyType.HOUSE,
                'listing_type': Property.ListingType.SALE,
                'status': Property.Status.AVAILABLE,
                'price': '450000000',
                'bedrooms': 5,
                'bathrooms': 6,
                'area_sqm': '650',
                'description': 'Real property created from admin dashboard.',
                'featured': True,
            },
        )
        self.assertEqual(resp.status_code, 302)
        home_resp = self.client.get('/')
        self.assertContains(home_resp, 'Admin Live Mansion')
        props_resp = self.client.get('/properties.html')
        self.assertContains(props_resp, 'Admin Live Mansion')

    def test_admin_blog_crud_and_public_rendering(self):
        self.client.force_login(self.admin_user)
        create_resp = self.client.post(
            reverse('admin:blog_create'),
            {
                'title': 'Port Harcourt Market Update',
                'category': 'MARKET REPORT',
                'read_time_minutes': 6,
                'author_name': 'Chidi Admin',
                'excerpt': 'A fresh look at residential demand in Old GRA.',
                'content': 'Full article content for Port Harcourt buyers.',
                'featured': True,
                'published': True,
            },
        )
        self.assertEqual(create_resp.status_code, 302)
        post = BlogPost.objects.get(title='Port Harcourt Market Update')

        blogs_resp = self.client.get('/blogs.html')
        self.assertEqual(blogs_resp.status_code, 200)
        self.assertContains(blogs_resp, 'Port Harcourt Market Update')

        detail_resp = self.client.get(reverse('blog-detail', args=[post.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Full article content for Port Harcourt buyers.')

        del_resp = self.client.post(reverse('admin:blog_delete', args=[post.pk]))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(BlogPost.objects.filter(pk=post.pk).exists())

    def test_blog_comments_and_nested_replies(self):
        post = BlogPost.objects.create(
            title='Guide to Old GRA',
            excerpt='Quiet streets and leafy avenues.',
            content='Detailed guide body.',
            published=True,
        )
        detail_url = reverse('blog-detail', args=[post.slug])

        # Visitor posts top-level comment via AJAX
        comment_resp = self.client.post(
            detail_url,
            {'author_name': 'Timi O.', 'body': 'Great insights on Old GRA!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(comment_resp.status_code, 200)
        comment_data = comment_resp.json()
        self.assertTrue(comment_data['ok'])
        parent_id = comment_data['comment']['id']

        # Signed-in user posts a nested reply
        self.client.force_login(self.homebuyer)
        reply_resp = self.client.post(
            detail_url,
            {'parent_id': parent_id, 'body': 'Totally agree with this!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(reply_resp.status_code, 200)
        self.assertEqual(reply_resp.json()['comment']['parent_id'], parent_id)
        self.assertEqual(BlogComment.objects.filter(post=post).count(), 2)

        page_resp = self.client.get(detail_url)
        self.assertContains(page_resp, 'Great insights on Old GRA!')
        self.assertContains(page_resp, 'Totally agree with this!')

    def test_admin_chat_links_to_property_record(self):
        from auth_app.models import UserProfile
        UserProfile.objects.update(last_seen=None)

        thread = TourChatThread.objects.create(
            homebuyer=self.homebuyer,
            property_ref=self.property,
            property_title=self.property.title,
            property_location=self.property.location,
        )
        self.client.force_login(self.admin_user)
        resp = self.client.get(reverse('admin:chat_detail', args=[thread.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, reverse('admin:property_update', args=[self.property.pk]))

    def test_signup_whatsapp_number_visible_to_admin(self):
        signup_page = self.client.get(reverse('public-signup'))
        self.assertContains(signup_page, 'WhatsApp number', count=1)
        signup_resp = self.client.post(
            reverse('public-signup'),
            {
                'full_name': 'Ngozi Eze',
                'email': 'ngozi@example.com',
                'whatsapp_number': '08012345678',
                'password1': 'StrongPass-991!',
                'password2': 'StrongPass-991!',
                'terms_accepted': True,
            },
        )
        self.assertEqual(signup_resp.status_code, 302)
        buyer = get_user_model().objects.get(email='ngozi@example.com')
        self.assertEqual(buyer.norvel_profile.whatsapp_number, '08012345678')
        self.assertEqual(buyer.norvel_profile.whatsapp_digits, '2348012345678')

        self.client.force_login(self.admin_user)
        buyers_resp = self.client.get(reverse('admin:homebuyer_list'))
        self.assertContains(buyers_resp, 'https://wa.me/2348012345678')

        from auth_app.models import UserProfile
        UserProfile.objects.update(last_seen=None)

        thread = TourChatThread.objects.create(
            homebuyer=buyer,
            property_ref=self.property,
            property_title=self.property.title,
        )
        chat_resp = self.client.get(reverse('admin:chat_detail', args=[thread.pk]))
        self.assertContains(chat_resp, 'https://wa.me/2348012345678')

    def test_blog_detail_uses_shared_hero_and_continue_reading_cards(self):
        main_post = BlogPost.objects.create(
            title='Main Story',
            excerpt='Main excerpt.',
            content='Main content.',
            published=True,
        )
        BlogPost.objects.create(
            title='Related Story',
            excerpt='Related excerpt.',
            content='Related content.',
            published=True,
        )
        resp = self.client.get(reverse('blog-detail', args=[main_post.slug]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'info-header-banner blog-header-banner')
        self.assertContains(resp, 'continue-card')
        self.assertContains(resp, 'Related Story')

    def test_subscribe_and_property_blog_notifications(self):
        mail.outbox.clear()
        sub_resp = self.client.post(
            reverse('subscribe'),
            {'email': 'subscriber@example.com'},
        )
        self.assertEqual(sub_resp.status_code, 200)
        self.assertTrue(sub_resp.json()['ok'])
        self.assertTrue(NewsletterSubscriber.objects.filter(email='subscriber@example.com').exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('subscribed', mail.outbox[0].subject.lower())

        mail.outbox.clear()
        self.client.force_login(self.admin_user)
        self.client.post(
            reverse('admin:property_create'),
            {
                'title': 'New Villa Alert',
                'address': '10 Oak Street',
                'location': 'Old GRA',
                'property_type': Property.PropertyType.HOUSE,
                'listing_type': Property.ListingType.SALE,
                'status': Property.Status.AVAILABLE,
                'price': '300000000',
                'bedrooms': 4,
                'bathrooms': 4,
                'area_sqm': '500',
                'description': 'Brand new listing.',
            },
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('New Villa Alert', mail.outbox[0].subject)
        self.assertIn('subscriber@example.com', mail.outbox[0].bcc)

        mail.outbox.clear()
        self.client.post(
            reverse('admin:blog_create'),
            {
                'title': 'New Journal Alert',
                'category': 'LOCAL GUIDE',
                'read_time_minutes': 5,
                'author_name': 'Norvel Team',
                'excerpt': 'Quick summary.',
                'content': 'Full story.',
                'published': True,
            },
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('New Journal Alert', mail.outbox[0].subject)
        self.assertIn('subscriber@example.com', mail.outbox[0].bcc)

    def test_contact_form_and_signup_welcome_emails(self):
        mail.outbox.clear()
        contact_resp = self.client.post(
            reverse('contact-submit'),
            {
                'name': 'Dapo Ade',
                'email': 'dapo@example.com',
                'topic': 'Buying a home',
                'message': 'Interested in Old GRA villas.',
            },
        )
        self.assertEqual(contact_resp.status_code, 200)
        self.assertTrue(ContactInquiry.objects.filter(email='dapo@example.com').exists())
        self.assertEqual(len(mail.outbox), 2)

        mail.outbox.clear()
        self.client.post(
            reverse('public-signup'),
            {
                'full_name': 'Welcome Buyer',
                'email': 'welcome@example.com',
                'whatsapp_number': '08098765432',
                'password1': 'StrongPass-992!',
                'password2': 'StrongPass-992!',
                'terms_accepted': True,
            },
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Welcome to Spers Properties', mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, ['welcome@example.com'])

    def test_team_credentials_permissions_and_chat_alert_emails(self):
        view_blog = Permission.objects.get(codename='view_blogpost')
        add_blog = Permission.objects.get(codename='add_blogpost')
        group = Group.objects.create(name='Journal Writers')
        group.permissions.set([view_blog])

        self.client.force_login(self.admin_user)
        mail.outbox.clear()
        self.client.post(
            reverse('admin:team_create'),
            {
                'username': 'writer@norvel.test',
                'email': 'writer@norvel.test',
                'first_name': 'Kemi',
                'last_name': 'Writer',
                'password': 'Team-Password-42!',
                'is_active': 'on',
                'groups': [group.pk],
            },
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Team-Password-42!', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ['writer@norvel.test'])

        writer = get_user_model().objects.get(username='writer@norvel.test')
        mail.outbox.clear()
        self.client.post(
            reverse('admin:group_update', args=[group.pk]),
            {'name': 'Journal Writers', 'permissions': [view_blog.pk, add_blog.pk], 'members': [writer.pk]},
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Permissions Were Updated', mail.outbox[0].subject)

        from auth_app.models import UserProfile
        UserProfile.objects.update(last_seen=None)

        thread = TourChatThread.objects.create(
            homebuyer=self.homebuyer,
            property_ref=self.property,
            property_title=self.property.title,
        )
        self.client.force_login(self.homebuyer)
        mail.outbox.clear()
        self.client.post(
            f"{reverse('homebuyer:tour_chat')}?thread={thread.pk}",
            {'body': 'Anyone available for a tour today?'},
        )
        self.assertTrue(any('Awaiting Homebuyer Chat' in m.subject for m in mail.outbox))

        self.client.force_login(self.admin_user)
        mail.outbox.clear()
        self.client.post(
            reverse('admin:chat_detail', args=[thread.pk]),
            {'body': 'Yes, we can host you at 2 PM today!'},
        )
        self.assertTrue(any('Reminder: Reply waiting' in m.subject for m in mail.outbox))

    def test_3d_loader_renders_on_frontend_pages(self):
        resp = self.client.get('/')
        self.assertContains(resp, 'norvel-3d-loader')

    def test_seed_content_command_is_idempotent(self):
        call_command('seed_content')
        first_props = Property.objects.count()
        first_blogs = BlogPost.objects.count()
        first_videos = PropertyVideo.objects.count()
        self.assertGreaterEqual(first_props, 5)
        self.assertGreaterEqual(first_blogs, 3)
        self.assertGreaterEqual(first_videos, 5)

        call_command('seed_content')
        self.assertEqual(Property.objects.count(), first_props)
        self.assertEqual(BlogPost.objects.count(), first_blogs)
        self.assertEqual(PropertyVideo.objects.count(), first_videos)

    def test_centralized_seo_extends_across_pages_and_sitemaps(self):
        post = BlogPost.objects.create(
            title='Port Harcourt Living Guide',
            category='LOCAL GUIDE',
            excerpt='A complete guide to Port Harcourt neighbourhoods.',
            content='Details on Old GRA and Woji.',
            published=True,
        )

        for path, expected_snippet in (
            ('/', 'RealEstateAgent'),
            ('/properties.html', 'Properties for Sale &amp; Rent in Port Harcourt'),
            ('/about.html', 'About Spers Properties'),
            ('/blogs.html', 'Real Estate Journal'),
            ('/contact.html', 'Contact Spers Properties'),
        ):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, '<link rel="canonical"')
            self.assertContains(resp, 'property="og:title"')
            self.assertContains(resp, 'property="og:image"')
            self.assertContains(resp, 'property="og:image:secure_url"')
            self.assertContains(resp, 'property="og:image:width"')
            self.assertContains(resp, 'property="og:image:height"')
            self.assertContains(resp, 'property="og:image:type"')
            self.assertContains(resp, 'name="twitter:card"')
            self.assertContains(resp, 'application/ld+json')
            self.assertContains(resp, expected_snippet)

        video_obj = PropertyVideo.objects.create(
            title='WhatsApp Shared Villa Tour',
            location='Old GRA, Port Harcourt',
            video_url='https://cdn.coverr.co/videos/coverr-villa-with-a-swimming-pool-6618/720p.mp4',
            poster_url='https://cdn.coverr.co/videos/coverr-villa-with-a-swimming-pool-6618/thumbnail?width=1920',
            published=True,
        )
        video_share_resp = self.client.get(f'/?video={video_obj.pk}')
        self.assertEqual(video_share_resp.status_code, 200)
        self.assertContains(video_share_resp, 'WhatsApp Shared Villa Tour')
        self.assertContains(video_share_resp, 'coverr-villa-with-a-swimming-pool-6618/thumbnail')
        self.assertContains(video_share_resp, 'property="og:video"')
        video_obj.delete()

        detail_resp = self.client.get(reverse('blog-detail', args=[post.slug]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'content="article"')
        self.assertContains(detail_resp, 'BlogPosting')

        signin_resp = self.client.get('/signin.html')
        self.assertEqual(signin_resp.status_code, 200)
        self.assertContains(signin_resp, 'noindex, follow')

        robots_resp = self.client.get('/robots.txt')
        self.assertEqual(robots_resp.status_code, 200)
        self.assertContains(robots_resp, 'Sitemap:')
        self.assertContains(robots_resp, 'Disallow: /admin/')

        sitemap_resp = self.client.get('/sitemap.xml')
        self.assertEqual(sitemap_resp.status_code, 200)
        self.assertContains(sitemap_resp, '/properties.html')
        self.assertContains(sitemap_resp, reverse('blog-detail', args=[post.slug]))

    def test_admin_can_manage_property_videos_and_homepage_displays_them(self):
        fallback_home = self.client.get('/')
        self.assertEqual(fallback_home.status_code, 200)
        self.assertContains(fallback_home, 'id="video-showcase"')
        self.assertContains(fallback_home, 'data-video-carousel')
        self.assertContains(fallback_home, 'Chat Admin')
        self.assertContains(fallback_home, reverse('homebuyer:tour_chat'))

        with tempfile.TemporaryDirectory() as media_dir:
            with override_settings(MEDIA_ROOT=media_dir):
                self.client.force_login(self.admin_user)
                video_file = SimpleUploadedFile('tour.mp4', b'fake-mp4-data', content_type='video/mp4')
                create_resp = self.client.post(
                    reverse('admin:video_create'),
                    {
                        'title': 'Azubuogu Residence Walkthrough',
                        'location': 'Old GRA, Port Harcourt',
                        'property_ref': self.property.pk,
                        'video': video_file,
                        'caption': 'Private pool and courtyard tour',
                        'order': 1,
                        'published': 'on',
                    },
                )
                self.assertEqual(create_resp.status_code, 302)
                video = PropertyVideo.objects.get(title='Azubuogu Residence Walkthrough')

                list_resp = self.client.get(reverse('admin:video_list'))
                self.assertEqual(list_resp.status_code, 200)
                self.assertContains(list_resp, 'Azubuogu Residence Walkthrough')

                home_resp = self.client.get('/')
                self.assertEqual(home_resp.status_code, 200)
                self.assertContains(home_resp, 'Azubuogu Residence Walkthrough')
                self.assertContains(home_resp, 'data-video-carousel')
                self.assertContains(home_resp, 'data-video-volume')
                self.assertContains(home_resp, 'data-video-share')
                self.assertContains(home_resp, 'Chat Admin')

                second_video = PropertyVideo.objects.create(
                    title='Last Video Walkthrough',
                    location='Woji, Port Harcourt',
                    video_url='https://cdn.coverr.co/videos/coverr-modern-living-room-5377/720p.mp4',
                    order=99,
                    published=True,
                )
                shared_resp = self.client.get(f'/?video={second_video.pk}')
                self.assertEqual(shared_resp.status_code, 200)
                self.assertEqual(shared_resp.context['video_slides'][0]['id'], str(second_video.pk))
                second_video.delete()

                del_resp = self.client.post(reverse('admin:video_delete', args=[video.pk]))
                self.assertEqual(del_resp.status_code, 302)
                self.assertFalse(PropertyVideo.objects.filter(pk=video.pk).exists())

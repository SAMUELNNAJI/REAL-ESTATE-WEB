from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.templatetags.static import static
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .views import bad_request, page_not_found, permission_denied, server_error
from homebuyer.models import Property


class ErrorPageTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get('/missing-page/')

    def test_not_found_handler_renders_custom_page(self):
        response = page_not_found(self.request, Exception())

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'Page not found', status_code=404)

    def test_server_error_handler_renders_custom_page(self):
        response = server_error(self.request)

        self.assertEqual(response.status_code, 500)
        self.assertContains(response, 'Something went wrong', status_code=500)

    def test_bad_request_handler_uses_400_page(self):
        response = bad_request(self.request, Exception())

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'Bad request', status_code=400)

    def test_permission_denied_handler_uses_403_page(self):
        response = permission_denied(self.request, Exception())

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'Access denied', status_code=403)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver'])
    def test_not_found_route_uses_custom_error_template(self):
        response = Client().get('/page-that-does-not-exist/')

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'Page not found', status_code=404)


class ExistingFrontendTests(TestCase):
    def test_homepage_is_served_without_changing_its_design(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Find the home your')
        self.assertContains(response, 'PORT HARCOURT')
        self.assertContains(response, 'Old GRA · Woji · Rumuola')
        self.assertNotContains(response, 'Miami')
        self.assertContains(response, 'data-page-loader')
        self.assertContains(response, 'href="/favicon.png"')
        self.assertContains(response, 'data-price-slider="min"')
        self.assertContains(response, 'name="min_price"')
        self.assertContains(response, 'class="viewing-video"')
        self.assertContains(response, 'coverr-villa-with-a-swimming-pool-6618/720p.mp4')

    def test_homepage_categories_count_available_types_and_link_to_filtered_listings(self):
        Property.objects.create(
            title='Available villa',
            address='1 Garden Road',
            location='Old GRA',
            property_type=Property.PropertyType.HOUSE,
            price=500000,
        )
        Property.objects.create(
            title='Apartment under offer',
            address='2 Garden Road',
            location='Woji',
            property_type=Property.PropertyType.APARTMENT,
            status=Property.Status.UNDER_OFFER,
            price=800000,
        )
        Property.objects.create(
            title='Sold house',
            address='3 Garden Road',
            location='Woji',
            property_type=Property.PropertyType.HOUSE,
            status=Property.Status.SOLD,
            price=900000,
        )

        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {category['value']: category['count'] for category in response.context['property_categories']},
            {'house': 1, 'apartment': 1},
        )
        self.assertContains(response, 'properties.html?property_type=house')
        self.assertContains(response, 'properties.html?property_type=apartment')
        self.assertNotContains(response, 'properties.html?property_type=land')

    def test_hero_listing_card_uses_a_real_available_property(self):
        hero_home = Property.objects.create(
            title='Garden View Residence',
            address='1 Garden Road',
            location='Old GRA, Port Harcourt',
            property_type=Property.PropertyType.HOUSE,
            price=320000000,
            bedrooms=4,
            area_sqm=580,
            featured=True,
        )
        next_home = Property.objects.create(
            title='Woji Modern Apartment',
            address='2 Garden Road',
            location='Woji, Port Harcourt',
            property_type=Property.PropertyType.APARTMENT,
            price=145000000,
            bedrooms=3,
            area_sqm=240,
        )

        response = self.client.get('/')

        self.assertEqual(list(response.context['featured_properties']), [hero_home, next_home])
        self.assertContains(response, 'Garden View Residence')
        self.assertContains(response, '₦320,000,000')
        self.assertContains(response, 'Woji Modern Apartment')
        self.assertContains(response, 'data-hero-listing', count=2)
        self.assertContains(response, 'is-active')
        self.assertNotContains(response, 'The Bayshore House')

    def test_homepage_destinations_count_available_homes_and_link_to_location_results(self):
        old_gra_home = Property.objects.create(
            title='Old GRA listing',
            address='1 Garden Road',
            location='Old GRA, Port Harcourt',
            price=500000,
        )
        Property.objects.create(
            title='Old GRA apartment',
            address='2 Garden Road',
            location='Old GRA, Port Harcourt',
            property_type=Property.PropertyType.APARTMENT,
            status=Property.Status.UNDER_OFFER,
            price=800000,
        )
        Property.objects.create(
            title='Sold Woji home',
            address='3 Creek Road',
            location='Woji, Port Harcourt',
            status=Property.Status.SOLD,
            price=900000,
        )

        homepage = self.client.get('/')

        self.assertEqual(homepage.status_code, 200)
        destinations = {
            destination['location']: destination['home_count']
            for destination in homepage.context['property_destinations']
        }
        self.assertEqual(destinations, {'Old GRA, Port Harcourt': 2})
        self.assertContains(homepage, 'properties.html?location=')

        response = self.client.get('/properties.html', {'location': old_gra_home.location})

        self.assertEqual(
            {property.title for property in response.context['properties']},
            {'Old GRA listing', 'Old GRA apartment'},
        )

    def test_property_search_filters_by_listing_location_type_and_price(self):
        matching_property = Property.objects.create(
            title='Matching home',
            address='1 Garden Road',
            location='Old GRA',
            property_type=Property.PropertyType.HOUSE,
            listing_type=Property.ListingType.RENT,
            price=500000,
        )
        Property.objects.create(
            title='Below price range',
            address='2 Garden Road',
            location='Old GRA',
            property_type=Property.PropertyType.HOUSE,
            listing_type=Property.ListingType.RENT,
            price=100000,
        )
        Property.objects.create(
            title='For sale instead',
            address='3 Garden Road',
            location='Old GRA',
            property_type=Property.PropertyType.HOUSE,
            listing_type=Property.ListingType.SALE,
            price=500000,
        )

        response = self.client.get('/properties.html', {
            'listing_type': 'rent',
            'location': 'Old GRA',
            'property_type': 'house',
            'min_price': '300000',
            'max_price': '600000',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['properties']), [matching_property])
        self.assertContains(response, '₦500,000')

    def test_empty_search_suggests_other_homes_from_the_selected_area(self):
        area_suggestion = Property.objects.create(
            title='Old GRA alternative',
            address='4 Garden Road',
            location='Old GRA',
            property_type=Property.PropertyType.HOUSE,
            listing_type=Property.ListingType.RENT,
            price=100000000,
        )
        Property.objects.create(
            title='Different area home',
            address='5 Creek Road',
            location='Woji',
            property_type=Property.PropertyType.HOUSE,
            listing_type=Property.ListingType.SALE,
            price=700000000,
        )

        response = self.client.get('/properties.html', {
            'listing_type': 'sale',
            'location': 'Old GRA',
            'min_price': '500,000,000',
            'max_price': '1,000,000,000',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['properties']), [])
        self.assertEqual(list(response.context['suggested_properties']), [area_suggestion])
        self.assertContains(response, 'class="properties-empty search-empty-card"')
        self.assertContains(response, 'No exact matches in Old GRA.')
        self.assertContains(response, 'Here are some homes you may like.')
        self.assertContains(response, 'Other homes')
        self.assertContains(response, 'Old GRA alternative')
        self.assertContains(response, '₦100,000,000')
        self.assertNotContains(response, 'Different area home')

    def test_other_frontend_pages_render_from_templates_frontend(self):
        response = self.client.get('/about.html')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'About Spers Properties')

    def test_existing_stylesheet_is_served_from_static(self):
        response = self.client.get('/style.css')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/css')

    def test_brand_and_loader_assets_are_served(self):
        assets = {
            '/brand-mark.png': 'image/png',
            '/brand-logo.png': 'image/png',
            '/favicon.png': 'image/png',
            '/favicon.ico': 'image/vnd.microsoft.icon',
            '/page-loader.css': 'text/css',
            '/page-loader.js': 'application/javascript',
        }
        for asset_url, content_type in assets.items():
            with self.subTest(asset_url=asset_url):
                response = self.client.get(asset_url)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Content-Type'], content_type)
                self.assertTrue(b''.join(response.streaming_content))

    def test_existing_signin_url_displays_the_working_auth_form(self):
        response = self.client.get('/signin.html')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertNotContains(response, 'Demo only: this form does not send')


class AdminDashboardTests(TestCase):
    def test_dashboard_requires_staff_access(self):
        response = self.client.get('/admin/')

        self.assertRedirects(response, f'{reverse("auth_app:signin")}?next=/admin/')

    def test_dashboard_shows_live_property_metrics_for_staff(self):
        staff_user = get_user_model().objects.create_user(
            username='estate-manager',
            password='Secure-Dashboard-Pass-42!',
            is_staff=True,
        )
        staff_user.user_permissions.add(Permission.objects.get(codename='view_property'))
        self.client.force_login(staff_user)
        Property.objects.create(
            title='Garden Residence',
            address='12 Garden Avenue',
            location='Old GRA',
            price='125000000',
            status=Property.Status.AVAILABLE,
        )

        response = self.client.get('/admin/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Garden Residence')
        self.assertContains(response, '₦125,000,000')
        self.assertContains(response, 'Listing activity')
        self.assertContains(response, static('css/admin_dashboard.css'))
        self.assertContains(response, static('js/admin_dashboard.js'))
        self.assertContains(response, 'View all properties')
        self.assertNotContains(response, '/admin/homebuyer/property/')

    def test_property_management_creates_edits_filters_exports_and_deletes(self):
        admin_user = get_user_model().objects.create_superuser(
            username='estate-owner',
            email='owner@example.com',
            password='Secure-Owner-Password-42!',
        )
        self.client.force_login(admin_user)

        add_url = reverse('admin:property_create')
        response = self.client.post(add_url, {
            'title': 'Palm Residence',
            'address': '42 Palm Avenue',
            'location': 'Lekki',
            'property_type': 'house',
            'listing_type': 'sale',
            'status': 'available',
            'price': '95000000',
            'bedrooms': '4',
            'bathrooms': '3',
            'area_sqm': '240',
            'description': 'Bright family home',
            'featured': 'on',
        })
        self.assertRedirects(response, reverse('admin:property_list'))
        property_obj = Property.objects.get(title='Palm Residence')
        self.assertTrue(property_obj.featured)

        filtered = self.client.get(reverse('admin:property_list'), {'q': 'Lekki', 'status': 'available'})
        self.assertContains(filtered, 'Palm Residence')
        exported = self.client.get(reverse('admin:property_export'), {'q': 'Palm', 'status': 'available'})
        self.assertContains(exported, 'Palm Residence')
        self.assertEqual(exported['Content-Type'], 'text/csv; charset=utf-8')

        edit_response = self.client.post(reverse('admin:property_update', args=[property_obj.pk]), {
            'title': 'Palm Residence Updated',
            'address': '42 Palm Avenue',
            'location': 'Lekki',
            'property_type': 'house',
            'listing_type': 'sale',
            'status': 'draft',
            'price': '96000000',
            'bedrooms': '4',
            'bathrooms': '3',
            'area_sqm': '240',
            'description': 'Updated description',
        })
        self.assertRedirects(edit_response, reverse('admin:property_list'))
        property_obj.refresh_from_db()
        self.assertEqual(property_obj.title, 'Palm Residence Updated')
        self.assertEqual(property_obj.status, Property.Status.DRAFT)

        delete_response = self.client.post(reverse('admin:property_delete', args=[property_obj.pk]))
        self.assertRedirects(delete_response, reverse('admin:property_list'))
        self.assertFalse(Property.objects.filter(pk=property_obj.pk).exists())

    def test_superuser_can_manage_buyers_team_groups_and_password_without_django_admin(self):
        user_model = get_user_model()
        admin_user = user_model.objects.create_superuser(
            username='estate-owner',
            email='owner@example.com',
            password='Secure-Owner-Password-42!',
        )
        self.client.force_login(admin_user)

        buyer_response = self.client.post(reverse('admin:homebuyer_create'), {
            'username': 'buyer@example.com',
            'email': 'buyer@example.com',
            'first_name': 'Taylor',
            'last_name': 'Buyer',
            'password': 'Strong-Buyer-Password-42!',
            'is_active': 'on',
        })
        self.assertRedirects(buyer_response, reverse('admin:homebuyer_list'))
        buyer = user_model.objects.get(username='buyer@example.com')
        self.assertFalse(buyer.is_staff)
        self.assertTrue(buyer.check_password('Strong-Buyer-Password-42!'))

        permission = Permission.objects.get(codename='view_property')
        group_response = self.client.post(reverse('admin:group_create'), {
            'name': 'Listing viewers',
            'permissions': [permission.pk],
        })
        self.assertRedirects(group_response, reverse('admin:group_list'))
        group = Group.objects.get(name='Listing viewers')

        team_response = self.client.post(reverse('admin:team_create'), {
            'username': 'agent@example.com',
            'email': 'agent@example.com',
            'first_name': 'Avery',
            'last_name': 'Agent',
            'password': 'Strong-Agent-Password-42!',
            'is_active': 'on',
            'groups': [group.pk],
        })
        self.assertRedirects(team_response, reverse('admin:team_list'))
        agent = user_model.objects.get(username='agent@example.com')
        self.assertTrue(agent.is_staff)
        self.assertFalse(agent.is_superuser)
        self.assertIn(group, agent.groups.all())

        status_response = self.client.post(reverse('admin:team_toggle', args=[agent.pk]))
        self.assertRedirects(status_response, reverse('admin:team_list'))
        agent.refresh_from_db()
        self.assertFalse(agent.is_active)

        self.assertEqual(self.client.get('/admin/auth/user/').status_code, 404)

    def test_non_superuser_staff_cannot_manage_team_or_access_groups(self):
        staff_user = get_user_model().objects.create_user(
            username='estate-manager',
            password='Secure-Manager-Password-42!',
            is_staff=True,
        )
        self.client.force_login(staff_user)

        self.assertEqual(self.client.get(reverse('admin:team_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:group_list')).status_code, 403)

    def test_team_member_only_accesses_assigned_group_permissions(self):
        add_blog = Permission.objects.get(codename='add_blogpost')
        view_blog = Permission.objects.get(codename='view_blogpost')
        blog_group = Group.objects.create(name='Blog Editors')
        blog_group.permissions.set([add_blog, view_blog])

        blog_editor = get_user_model().objects.create_user(
            username='blog-editor',
            password='Blog-Editor-Password-42!',
            is_staff=True,
        )
        blog_editor.groups.add(blog_group)
        self.client.force_login(blog_editor)

        # Visiting /admin/ redirects to their permitted section (Blogs)
        index_resp = self.client.get(reverse('admin:index'))
        self.assertRedirects(index_resp, reverse('admin:blog_list'))

        # Can view and create blog posts, and sidebar hides unauthorized sections
        blog_list_resp = self.client.get(reverse('admin:blog_list'))
        self.assertEqual(blog_list_resp.status_code, 200)
        self.assertNotContains(blog_list_resp, reverse('admin:property_list'))
        self.assertNotContains(blog_list_resp, reverse('admin:homebuyer_list'))

        create_resp = self.client.post(reverse('admin:blog_create'), {
            'title': 'Editor Guide',
            'category': 'LOCAL GUIDE',
            'read_time_minutes': 4,
            'author_name': 'Blog Editor',
            'excerpt': 'Short excerpt.',
            'content': 'Full article content.',
            'published': True,
        })
        self.assertRedirects(create_resp, reverse('admin:blog_list'))

        # Denied on pages outside their access group
        self.assertEqual(self.client.get(reverse('admin:property_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:homebuyer_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:chat_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:team_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:group_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:property_create')).status_code, 403)

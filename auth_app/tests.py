from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.templatetags.static import static
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


class AuthenticationTests(TestCase):
    def test_signup_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse('auth_app:signup'),
            {
                'full_name': 'Taylor Buyer',
                'email': 'Taylor@example.com',
                'password1': 'Correct-Horse-Battery-42!',
                'password2': 'Correct-Horse-Battery-42!',
                'terms_accepted': 'on',
            },
        )

        self.assertRedirects(response, reverse('homebuyer:dashboard'))
        user = get_user_model().objects.get(email='taylor@example.com')
        self.assertEqual(user.username, 'taylor@example.com')
        self.assertEqual(user.first_name, 'Taylor')
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_signup_returns_to_safe_next_url(self):
        next_url = '/properties.html?resume_save=12'
        response = self.client.post(
            f"{reverse('auth_app:signup')}?next={next_url}",
            {
                'full_name': 'Taylor Buyer',
                'email': 'taylor-next@example.com',
                'password1': 'Correct-Horse-Battery-42!',
                'password2': 'Correct-Horse-Battery-42!',
                'terms_accepted': 'on',
                'next': next_url,
            },
        )

        self.assertRedirects(response, next_url)
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_signup_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse('auth_app:signup'),
            {
                'full_name': 'Taylor Buyer',
                'email': 'taylor@example.com',
                'password1': 'Correct-Horse-Battery-42!',
                'password2': 'Different-Horse-Battery-42!',
                'terms_accepted': 'on',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match.')

    def test_signin_uses_email_address(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username='taylor@example.com',
            email='taylor@example.com',
            password='Correct-Horse-Battery-42!',
        )

        response = self.client.post(
            reverse('auth_app:signin'),
            {'username': 'taylor@example.com', 'password': 'Correct-Horse-Battery-42!'},
        )

        self.assertRedirects(response, reverse('homebuyer:dashboard'))
        self.assertEqual(response.cookies[settings.SESSION_COOKIE_NAME]['max-age'], 86400)
        self.assertEqual(self.client.get(reverse('homebuyer:dashboard')).status_code, 200)

    def test_superuser_can_sign_in_with_username_and_reaches_admin(self):
        user_model = get_user_model()
        user_model.objects.create_superuser(
            username='norvel-admin',
            email='admin@example.com',
            password='Secure-Admin-Password-42!',
        )

        response = self.client.post(
            reverse('public-signin'),
            {'username': 'norvel-admin', 'password': 'Secure-Admin-Password-42!'},
        )

        self.assertRedirects(response, reverse('admin:index'))
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)

    def test_superuser_can_sign_in_with_email_address(self):
        user_model = get_user_model()
        user_model.objects.create_superuser(
            username='norvel-admin',
            email='admin@example.com',
            password='Secure-Admin-Password-42!',
        )

        response = self.client.post(
            reverse('auth_app:signin'),
            {'username': 'admin@example.com', 'password': 'Secure-Admin-Password-42!'},
        )

        self.assertRedirects(response, reverse('admin:index'))

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_password_reset_sends_account_recovery_email(self):
        get_user_model().objects.create_user(
            username='taylor@example.com',
            email='taylor@example.com',
            password='Correct-Horse-Battery-42!',
        )

        response = self.client.post(
            reverse('auth_app:password_reset'),
            {'email': 'taylor@example.com'},
        )

        self.assertRedirects(response, reverse('auth_app:password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('password-reset/confirm/', mail.outbox[0].body)

    def test_password_reset_updates_password_through_confirmation_flow(self):
        user = get_user_model().objects.create_user(
            username='taylor@example.com',
            email='taylor@example.com',
            password='Correct-Horse-Battery-42!',
        )
        uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        confirm_url = reverse(
            'auth_app:password_reset_confirm',
            kwargs={'uidb64': uidb64, 'token': token},
        )

        confirm_response = self.client.get(confirm_url, follow=True)

        self.assertEqual(confirm_response.status_code, 200)
        self.assertContains(confirm_response, 'Set a new password')
        self.assertContains(confirm_response, 'data-password-toggle')
        post_url = confirm_response.request['PATH_INFO']
        response = self.client.post(
            post_url,
            {
                'new_password1': 'New-Strong-Password-43!',
                'new_password2': 'New-Strong-Password-43!',
            },
        )

        self.assertRedirects(response, reverse('auth_app:password_reset_complete'))
        user.refresh_from_db()
        self.assertTrue(user.check_password('New-Strong-Password-43!'))

    def test_signin_and_signup_pages_include_header_and_password_toggles(self):
        signin_response = self.client.get(reverse('auth_app:signin'))
        signup_response = self.client.get(reverse('auth_app:signup'))

        self.assertContains(signin_response, 'info-header-banner')
        self.assertContains(signin_response, 'data-password-toggle')
        self.assertContains(signin_response, 'Forgot password?')
        self.assertContains(signup_response, 'info-header-banner')
        self.assertContains(signup_response, 'data-password-toggle')
        self.assertContains(signup_response, static('css/style.css'))

    def test_dashboard_redirects_anonymous_user_to_signin(self):
        response = self.client.get(reverse('homebuyer:dashboard'))

        self.assertRedirects(
            response,
            f'{reverse("auth_app:signin")}?next={reverse("homebuyer:dashboard")}',
        )

"""Signing in must not depend on a previously saved bearer token."""
from datetime import timedelta

from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import AdminUser


@override_settings(ALLOWED_HOSTS=['testserver'])
class AdminLoginTokenTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = AdminUser.objects.create_superuser(
            email='admin@example.invalid', password='Test-admin-login-93x', full_name='Test admin',
        )
        self.credentials = {'email': self.admin.email, 'password': 'Test-admin-login-93x'}

    def test_login_ignores_invalid_saved_token(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer obsolete-token')
        response = self.client.post('/api/v1/auth/admin/login/', self.credentials, format='json', secure=True)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIn('access', response.data)

    def test_login_ignores_expired_saved_token(self):
        token = AccessToken.for_user(self.admin)
        token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.post('/api/v1/auth/admin/login/', self.credentials, format='json', secure=True)
        self.assertEqual(response.status_code, 200, response.content)

    def test_login_still_checks_password(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer obsolete-token')
        response = self.client.post('/api/v1/auth/admin/login/', {
            **self.credentials, 'password': 'wrong-password',
        }, format='json', secure=True)
        self.assertEqual(response.status_code, 400)
        self.assertNotIn('access', response.data)

    def test_protected_profile_still_rejects_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer obsolete-token')
        response = self.client.get('/api/v1/auth/admin/me/', secure=True)
        self.assertEqual(response.status_code, 403)

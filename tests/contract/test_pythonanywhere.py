"""Exercise the free-tier profile with SQLite and its real demo data."""
import io
import os
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import AdminUser
from apps.candidates.models import Candidate
from apps.elections.models import Election
from apps.students.models import Student, UploadBatch
from apps.students.tasks import process_student_upload_batch
from apps.universities.models import University
from apps.voting.models import Ballot, VoteRecord


@skipUnless(getattr(settings, 'IS_PYTHONANYWHERE', False), 'PythonAnywhere profile only')
@override_settings(ALLOWED_HOSTS=['testserver'])
class PythonAnywhereDemoTest(TestCase):
    def setUp(self):
        cache.clear()
        self.passwords = patch.dict(os.environ, {
            'DEMO_ADMIN_PASSWORD': 'DemoAdmin-93x-testing',
            'DEMO_STUDENT_PASSWORD': 'DemoStudent-93x-testing',
        })
        self.passwords.start()
        self.addCleanup(self.passwords.stop)
        call_command('seed_pythonanywhere_demo', stdout=io.StringIO())
        self.client = APIClient()

    def test_profile_and_database_health(self):
        self.assertFalse(settings.DEBUG)
        self.assertTrue(settings.CELERY_TASK_ALWAYS_EAGER)
        self.assertEqual(settings.CELERY_BROKER_URL, 'memory://')
        self.assertFalse(settings.CORS_ALLOW_ALL_ORIGINS)
        self.assertFalse(settings.MOCK_SMS)
        response = self.client.get('/health/ready', secure=True)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['checks']['database'], 'ok')
        self.assertEqual(self.client.get('/health/ready').status_code, 301)

    def test_seed_is_repeatable_and_preserves_passwords_and_votes(self):
        models = (University, AdminUser, Student, Election, Candidate, Ballot, VoteRecord)
        counts = [model.objects.count() for model in models]
        student = Student.objects.get(email='student1@demo-kstu.invalid')
        password_hash = student.password
        with patch.dict(os.environ, {'DEMO_STUDENT_PASSWORD': 'AnotherPassword-93x'}):
            call_command('seed_pythonanywhere_demo', stdout=io.StringIO())
        student.refresh_from_db()
        self.assertEqual(student.password, password_hash)
        self.assertEqual([model.objects.count() for model in models], counts)
        self.assertEqual(counts, [2, 1, 6, 4, 6, 4, 4])

    def test_passwords_are_required_before_writing(self):
        with patch.dict(os.environ, {'DEMO_ADMIN_PASSWORD': ''}):
            with self.assertRaises(CommandError):
                call_command('seed_pythonanywhere_demo', stdout=io.StringIO())

    def test_demo_login_vote_and_duplicate_rejection(self):
        admin = self.client.post('/api/v1/auth/admin/login/', {
            'email': 'admin@demo.invalid', 'password': os.environ['DEMO_ADMIN_PASSWORD'],
        }, format='json', secure=True)
        self.assertEqual(admin.status_code, 200, admin.content)
        response = self.client.post('/api/v1/auth/student/login/', {
            'email': 'student1@demo-kstu.invalid', 'password': os.environ['DEMO_STUDENT_PASSWORD'],
        }, format='json', secure=True)
        self.assertEqual(response.status_code, 200, response.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['student_token']}")
        self.assertEqual(self.client.get('/api/v1/auth/student/me/', secure=True).status_code, 200)
        election = Election.objects.get(university__code='demo-kstu', status='active')
        payload = {'election_id': str(election.id), 'candidate_id': str(election.candidates.first().id)}
        response = self.client.post('/api/v1/voting/cast/', payload, format='json', secure=True)
        self.assertEqual(response.status_code, 200, response.content)
        response = self.client.post('/api/v1/voting/cast/', payload, format='json', secure=True)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['error']['code'], 'already_voted')
        call_command('seed_pythonanywhere_demo', refresh_election=True, stdout=io.StringIO())
        self.assertEqual(Ballot.objects.filter(election=election).count(), 1)
        self.assertEqual(VoteRecord.objects.filter(election=election).count(), 1)

    def test_upload_runs_without_a_broker(self):
        university = University.objects.get(code='demo-kstu')
        batch = UploadBatch.objects.create(university=university, file_name='demo.csv')
        result = process_student_upload_batch.delay(
            str(batch.id), b'student_id,full_name,phone,course\nIMPORT-DEMO,Demo Import,+996700000001,2\n', 'demo.csv',
        )
        self.assertTrue(result.successful(), result.result)
        batch.refresh_from_db()
        self.assertEqual(batch.status, UploadBatch.Status.COMPLETED)
        self.assertEqual(batch.success_count, 1, batch.errors_detail)

    def test_cors_and_static_and_public_content(self):
        origin = settings.CORS_ALLOWED_ORIGINS[0]
        response = self.client.get('/api/v1/universities/', secure=True, HTTP_ORIGIN=origin)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Access-Control-Allow-Origin'], origin)
        denied = self.client.get('/api/v1/universities/', secure=True, HTTP_ORIGIN='https://untrusted.invalid')
        self.assertNotIn('Access-Control-Allow-Origin', denied)
        for endpoint in ('news', 'faqs', 'pages/privacy'):
            response = self.client.get(f'/api/v1/{endpoint}/', secure=True)
            self.assertEqual(response.status_code, 200, response.content)
        static = self.client.get('/static/admin/css/base.css', secure=True)
        self.assertEqual(static.status_code, 200)
        static.close()

    @override_settings(CORS_ALLOWED_ORIGINS=['https://dobush.kg', 'https://www.dobush.kg'])
    def test_frontend_preflight_for_apex_and_www(self):
        for origin in ('https://dobush.kg', 'https://www.dobush.kg'):
            for path, method in (('/api/v1/universities/', 'GET'),
                                 ('/api/v1/auth/student/login/', 'POST')):
                with self.subTest(origin=origin, path=path):
                    response = self.client.options(
                        path, secure=True, HTTP_ORIGIN=origin,
                        HTTP_ACCESS_CONTROL_REQUEST_METHOD=method,
                        HTTP_ACCESS_CONTROL_REQUEST_HEADERS='content-type,authorization',
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response['Access-Control-Allow-Origin'], origin)
                    self.assertIn(method, response['Access-Control-Allow-Methods'])
                    self.assertIn('content-type', response['Access-Control-Allow-Headers'])

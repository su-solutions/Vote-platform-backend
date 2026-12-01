"""Small, repeatable demo dataset; no real student data or fixed passwords."""
import os
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import AdminUser
from apps.candidates.models import Candidate
from apps.elections.models import Election
from apps.students.models import Student
from apps.universities.models import University
from apps.voting.models import Ballot, VoteRecord


class Command(BaseCommand):
    help = 'Create PythonAnywhere demo users, elections, candidates and site content.'

    def add_arguments(self, parser):
        parser.add_argument('--refresh-election', action='store_true',
                            help='Reopen the demo election for 30 days, keeping existing votes.')

    @transaction.atomic
    def handle(self, *args, **options):
        if not getattr(settings, 'IS_PYTHONANYWHERE', False):
            raise CommandError('Use --settings=config.settings_pythonanywhere for this demo command.')
        passwords = {
            'admin': os.getenv('DEMO_ADMIN_PASSWORD', ''),
            'student': os.getenv('DEMO_STUDENT_PASSWORD', ''),
        }
        for role, password in passwords.items():
            if not password:
                raise CommandError(f'Set DEMO_{role.upper()}_PASSWORD in .env first.')
            try:
                validate_password(password)
            except ValidationError as exc:
                raise CommandError(f'DEMO_{role.upper()}_PASSWORD: {"; ".join(exc.messages)}') from exc

        now = timezone.now()
        admin, created = AdminUser.objects.get_or_create(
            email='admin@demo.invalid',
            defaults={'full_name': 'Демо администратор', 'role': AdminUser.Role.SUPER_ADMIN,
                      'is_staff': True, 'is_superuser': True, 'is_active': True},
        )
        if created:
            admin.set_password(passwords['admin'])
            admin.save()

        for code, name, name_ky in [
            ('demo-kstu', 'КГТУ — демо', 'КМТУ — демо'),
            ('demo-auca', 'АУЦА — демо', 'БААУ — демо'),
        ]:
            university, _ = University.objects.get_or_create(
                code=code, defaults={'name': name, 'name_ky': name_ky, 'is_active': True},
            )
            students = []
            for number in range(1, 4):
                student, _ = Student.objects.get_or_create(
                    email=f'student{number}@{code}.invalid',
                    defaults={'university': university, 'student_id': f'DEMO-{code}-{number}',
                              'full_name': f'Демо студент {number} ({name})',
                              'faculty': 'Информационные технологии', 'group': 'ДЕМО-1',
                              'course': number, 'password': make_password(passwords['student'])},
                )
                students.append(student)

            election, created = Election.objects.get_or_create(
                university=university, title='Демонстрационные выборы студенческого президента',
                defaults={'status': Election.Status.ACTIVE, 'starts_at': now - timedelta(hours=1),
                          'ends_at': now + timedelta(days=30), 'description': 'Тестовое голосование Dobush.'},
            )
            if not created and options['refresh_election']:
                election.status = Election.Status.ACTIVE
                election.starts_at = now - timedelta(hours=1)
                election.ends_at = now + timedelta(days=30)
                election.save(update_fields=['status', 'starts_at', 'ends_at'])

            for number, full_name in enumerate(['Айбек — демо кандидат', 'Айсулуу — демо кандидат'], 1):
                Candidate.objects.get_or_create(
                    election=election, full_name=full_name,
                    defaults={'university': university, 'faculty': 'Информационные технологии',
                              'course': number, 'position': 'Президент студенческого совета',
                              'short_bio': 'Вымышленный кандидат для проверки платформы.',
                              'program': 'Развитие студенческих клубов и улучшение кампуса.', 'order': number},
                )

            finished, created = Election.objects.get_or_create(
                university=university, title='Завершённые демонстрационные выборы',
                defaults={'status': Election.Status.FINISHED, 'starts_at': now - timedelta(days=3),
                          'ends_at': now - timedelta(days=1)},
            )
            winner, _ = Candidate.objects.get_or_create(
                election=finished, full_name='Демо победитель', defaults={'university': university},
            )
            if created:
                for student in students[:2]:
                    VoteRecord.objects.create(election=finished, student=student)
                    Ballot.objects.create(election=finished, candidate=winner)

        call_command('seed_content', stdout=self.stdout)
        self.stdout.write(self.style.SUCCESS(
            'Demo ready: admin@demo.invalid; student1@demo-kstu.invalid (also student2/3, demo-auca). '
            'Passwords come from .env. Existing passwords and votes were preserved.'
        ))

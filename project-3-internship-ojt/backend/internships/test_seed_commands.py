from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings

from internships.models import Accomplishment, AttendanceRecord, Evaluation, Placement

User = get_user_model()


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SeedCommandTests(TestCase):
    def test_original_demo_keeps_minimal_mode(self):
        call_command('seed_demo', interns=0, seed=2026, stdout=StringIO())

        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Placement.objects.count(), 1)
        self.assertTrue(User.objects.get(username='intern').check_password('Intern@12345'))

    def test_roster_assigns_ten_interns_per_supervisor_and_can_be_repeated(self):
        call_command('seed_roster', stdout=StringIO())
        self.assertEqual(User.objects.filter(role=User.Role.INTERN).count(), 30)
        self.assertEqual(User.objects.filter(role=User.Role.SUPERVISOR).count(), 3)
        self.assertEqual(Placement.objects.count(), 30)
        for username in ['supervisor', 'supervisor2', 'supervisor3']:
            supervisor = User.objects.get(username=username)
            self.assertTrue(supervisor.check_password('Super@12345'))
            self.assertEqual(Placement.objects.filter(supervisor=supervisor).count(), 10)

        models = [User, Placement, AttendanceRecord, Accomplishment, Evaluation]
        counts = [model.objects.count() for model in models]
        call_command('seed_roster', stdout=StringIO())
        self.assertEqual([model.objects.count() for model in models], counts)

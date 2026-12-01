from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from .models import MarketAnalysis


class AccountTests(TestCase):
    password = 'A-long-unique-test-passphrase-731!'

    def register(self, email='Example@Example.com', **extra):
        return self.client.post(reverse('crypto:create_account'), {'email': email, 'password': self.password, 'confirm-password': self.password, **extra})

    def test_registration_hashes_password_and_normalizes_email(self):
        self.assertRedirects(self.register(), reverse('crypto:login'))
        user = get_user_model().objects.get(username='example@example.com')
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(user.check_password(self.password))

    def test_duplicate_email_and_mismatched_password_are_rejected(self):
        self.register()
        self.assertEqual(self.register(email='EXAMPLE@example.com').status_code, 400)
        self.assertEqual(self.register(email='second@example.com', **{'confirm-password': 'different'}).status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_weak_password_is_rejected(self):
        self.assertEqual(self.register(password='12345678', **{'confirm-password': '12345678'}).status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_private_dashboard_requires_login(self):
        self.assertRedirects(self.client.get(reverse('crypto:assets')), reverse('crypto:login') + '?next=/assets/')

    def test_login_creates_session_blocks_external_next_and_logout_is_post_only(self):
        self.register()
        response = self.client.post(reverse('crypto:login'), {'email': 'EXAMPLE@example.com', 'password': self.password, 'next': 'https://example.org/steal'})
        self.assertRedirects(response, reverse('crypto:assets'))
        self.assertIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.get(reverse('crypto:logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('crypto:logout')), reverse('crypto:index'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_csrf_is_required_for_post(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse('crypto:login'), {'email': 'example@example.com', 'password': self.password}).status_code, 403)


class ExportTests(TestCase):
    def analysis(self, symbol, synthetic):
        return MarketAnalysis.objects.create(symbol=symbol, source='Sample' if synthetic else 'PRIVATE-DATA-MUST-NOT-EXPORT', is_synthetic=synthetic, observation_date=date(2024, 1, 1), forecast_date=date(2024, 1, 2), last_close=100, forecast=101, metrics={'train_rows': 40, 'test_rows': 15, 'models': {}, 'ensemble_mae': 1, 'baseline_mae': 1.2})

    def test_demo_and_static_export_exclude_imported_data_and_accounts(self):
        self.analysis('SYNTHETIC', True)
        self.analysis('PRIVATE', False)
        self.assertContains(self.client.get(reverse('crypto:demo')), 'SYNTHETIC')
        self.assertNotContains(self.client.get(reverse('crypto:demo')), 'PRIVATE-DATA')
        with TemporaryDirectory(prefix='smartfinance-export-test-') as folder:
            call_command('export_demo', output=folder, verbosity=0)
            root = Path(folder)
            html = (root / 'index.html').read_text(encoding='utf-8')
            self.assertIn('SYNTHETIC', html)
            self.assertNotIn('PRIVATE-DATA', html)
            self.assertNotIn('<form', html)
            self.assertIn('static/css/style.css', html)
            self.assertTrue((root / 'static/js/demo.js').is_file())

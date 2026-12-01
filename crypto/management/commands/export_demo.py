from pathlib import Path
import shutil
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.template.loader import render_to_string
from crypto.models import MarketAnalysis


class Command(BaseCommand):
    help = 'Export a read-only static demo containing synthetic analyses only.'

    def add_arguments(self, parser):
        parser.add_argument('--output', default='docs')

    def handle(self, *args, **options):
        root = Path(options['output']).resolve()
        if root == settings.BASE_DIR.resolve() or settings.BASE_DIR.resolve().is_relative_to(root):
            raise CommandError('Choose a separate export directory.')
        analyses = list(MarketAnalysis.objects.filter(is_synthetic=True))
        if not analyses:
            raise CommandError('Generate sample analyses first with train_models --source sample.')
        root.mkdir(parents=True, exist_ok=True)
        html = render_to_string('assets.html', {'analyses': analyses, 'static_export': True, 'public_demo': True})
        (root / 'index.html').write_text(html, encoding='utf-8')
        (root / '.nojekyll').touch()
        # Explicit allowlist: no database, account information, credentials or logs are exported.
        for relative in ['css/style.css', 'images/logo.svg', 'js/demo.js']:
            target = root / 'static' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(settings.BASE_DIR / 'static' / relative, target)
        self.stdout.write(self.style.SUCCESS(f'Static synthetic demo exported to {root}.'))

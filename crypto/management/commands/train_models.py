from django.core.management.base import BaseCommand, CommandError
from crypto.models import MarketAnalysis
from machine_learning.data_processing import get_symbols
from machine_learning.prediction import run_experiment


class Command(BaseCommand):
    help = 'Train, evaluate and store local academic analyses. Synthetic data is the default.'

    def add_arguments(self, parser):
        parser.add_argument('--source', choices=['sample', 'csv', 'remote'], default='sample')
        parser.add_argument('--symbol', action='append', choices=get_symbols())
        parser.add_argument('--csv')

    def handle(self, *args, **options):
        symbols = options['symbol'] or get_symbols()
        if options['source'] == 'csv' and (len(symbols) != 1 or not options['csv']):
            raise CommandError('CSV input requires exactly one --symbol and a --csv path.')
        failures = []
        for symbol in symbols:
            try:
                result = run_experiment(symbol, source=options['source'], csv_path=options['csv'])
                MarketAnalysis.objects.update_or_create(symbol=symbol, defaults={key: value for key, value in result.items() if key != 'symbol'})
                self.stdout.write(self.style.SUCCESS(f'{symbol}: analysis saved; source={options["source"]}.'))
            except Exception as error:
                failures.append(symbol)
                self.stderr.write(f'{symbol}: {type(error).__name__}: {error}')
        if failures:
            raise CommandError('No new result was saved for: ' + ', '.join(failures))

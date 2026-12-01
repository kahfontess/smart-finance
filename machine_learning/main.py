import argparse
import json
from .data_processing import get_symbols
from .prediction import run_experiment


def main():
    parser = argparse.ArgumentParser(description='Run an academic next-day price experiment.')
    parser.add_argument('--symbol', choices=get_symbols(), default='BTC')
    parser.add_argument('--source', choices=['sample', 'csv', 'remote'], default='sample')
    parser.add_argument('--csv')
    args = parser.parse_args()
    print(json.dumps(run_experiment(args.symbol, source=args.source, csv_path=args.csv), ensure_ascii=False, default=str, indent=2))


if __name__ == '__main__':
    main()

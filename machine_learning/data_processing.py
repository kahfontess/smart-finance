from dataclasses import dataclass
from io import StringIO
import numpy as np
import pandas as pd
import requests

SYMBOLS = ('BTC', 'ETH', 'BNB')


def get_symbols():
    return list(SYMBOLS)


def sample_frame(symbol='BTC', rows=180):
    """Deterministic synthetic data, not historical quotations."""
    if symbol not in SYMBOLS:
        raise ValueError('Unsupported sample symbol.')
    scale = {'BTC': 100_000, 'ETH': 8_000, 'BNB': 1_500}[symbol]
    rng = np.random.default_rng(42 + SYMBOLS.index(symbol))
    close = scale * np.exp(np.cumsum(rng.normal(0.0005, 0.012, rows)))
    opening = np.r_[close[0], close[:-1]]
    return pd.DataFrame({'Date': pd.date_range('2024-01-01', periods=rows), 'Open': opening, 'High': np.maximum(opening, close) * 1.008, 'Low': np.minimum(opening, close) * 0.992, 'Close': close})


def read_csv(symbol, source='sample', csv_path=None):
    if source == 'sample':
        return sample_frame(symbol)
    if source == 'csv':
        if csv_path is None:
            raise ValueError('A CSV path is required.')
        return pd.read_csv(csv_path)
    if source != 'remote' or symbol not in SYMBOLS:
        raise ValueError('Use sample, csv or a supported remote symbol.')
    url = f'https://www.cryptodatadownload.com/cdd/Binance_{symbol}BRL_d.csv'
    response = requests.get(url, timeout=(5, 20))
    response.raise_for_status()
    if len(response.content) > 20_000_000:
        raise ValueError('CSV exceeds the supported size.')
    return pd.read_csv(StringIO(response.text), skiprows=1)


def normalize_frame(frame):
    names = {str(column).strip().casefold(): column for column in frame.columns}
    required = ('date', 'open', 'high', 'low', 'close')
    if any(name not in names for name in required):
        raise ValueError('CSV requires Date, Open, High, Low and Close columns.')
    data = frame[[names[name] for name in required]].copy()
    data.columns = ['Date', 'Open', 'High', 'Low', 'Close']
    data['Date'] = pd.to_datetime(data['Date'], utc=True, errors='raise').dt.tz_convert(None).dt.normalize()
    if data['Date'].duplicated().any():
        raise ValueError('Duplicate dates are not supported.')
    data = data.sort_values('Date').set_index('Date')
    for column in ['Open', 'High', 'Low', 'Close']:
        data[column] = pd.to_numeric(data[column], errors='raise')
    if not np.isfinite(data.to_numpy()).all() or (data <= 0).any().any():
        raise ValueError('Prices must be finite positive numbers.')
    if (data['High'] < data[['Open', 'Close', 'Low']].max(axis=1)).any() or (data['Low'] > data[['Open', 'Close', 'High']].min(axis=1)).any():
        raise ValueError('Invalid OHLC range.')
    if len(data) < 60:
        raise ValueError('At least 60 daily observations are required.')
    if not (data.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all():
        raise ValueError('Observations must be consecutive daily records.')
    return data


def create_lagged_features(frame, lags=3):
    features = frame[['Open', 'High', 'Low', 'Close']].copy()
    for lag in range(1, lags + 1):
        features[f'Close_lag_{lag}'] = frame['Close'].shift(lag)
    features['Return_1'] = frame['Close'].pct_change()
    return features


@dataclass
class PreparedData:
    train_x: pd.DataFrame
    test_x: pd.DataFrame
    train_y: pd.Series
    test_y: pd.Series
    latest_x: pd.DataFrame
    last_close: float
    observation_date: pd.Timestamp
    forecast_date: pd.Timestamp


def prepare_frame(frame, test_fraction=0.25):
    if not 0.1 <= test_fraction <= 0.4:
        raise ValueError('Test fraction must be between 0.1 and 0.4.')
    data = normalize_frame(frame)
    features = create_lagged_features(data)
    target = data['Close'].shift(-1)
    valid = features.notna().all(axis=1) & target.notna()
    x, y = features.loc[valid], target.loc[valid]
    split = int(len(x) * (1 - test_fraction))
    # The one-day embargo keeps the final training target before the first test observation.
    return PreparedData(x.iloc[:split - 1], x.iloc[split:], y.iloc[:split - 1], y.iloc[split:], features.iloc[[-1]], float(data['Close'].iloc[-1]), data.index[-1], data.index[-1] + pd.Timedelta(days=1))


def prepare_data(symbol, source='sample', csv_path=None):
    return prepare_frame(read_csv(symbol, source=source, csv_path=csv_path))

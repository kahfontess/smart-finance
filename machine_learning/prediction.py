import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, r2_score
from .data_processing import prepare_data, prepare_frame, read_csv
from .models_tuning import tune_all_models


def run_experiment(symbol='BTC', source='sample', csv_path=None):
    raw = read_csv(symbol, source=source, csv_path=csv_path)
    prepared = prepare_frame(raw)
    models = tune_all_models(prepared.train_x, prepared.train_y)
    # Parameters are selected on training folds only; holdout data is never used for selection.
    model_metrics = {}
    test_predictions = []
    future_predictions = []
    known_x = pd.concat([prepared.train_x, prepared.test_x])
    known_y = pd.concat([prepared.train_y, prepared.test_y])
    for name, model in models.items():
        prediction = model.predict(prepared.test_x)
        model_metrics[name] = {'mae': float(mean_absolute_error(prepared.test_y, prediction)), 'r2': float(r2_score(prepared.test_y, prediction))}
        test_predictions.append(prediction)
        final_model = clone(model).fit(known_x, known_y)
        future_predictions.append(float(final_model.predict(prepared.latest_x)[0]))
    ensemble = np.mean(test_predictions, axis=0)
    metrics = {
        'models': model_metrics,
        'ensemble_mae': float(mean_absolute_error(prepared.test_y, ensemble)),
        'baseline_mae': float(mean_absolute_error(prepared.test_y, prepared.test_x['Close'])),
        'test_rows': len(prepared.test_y),
        'train_rows': len(prepared.train_y),
        'test_first_observation': str(prepared.test_x.index.min().date()),
        'test_last_observation': str(prepared.test_x.index.max().date()),
        'method': 'chronological holdout; one-day embargo; TimeSeriesSplit(gap=1) tuning on training data',
    }
    return {
        'symbol': symbol,
        'source': 'Dados sintéticos reproduzíveis' if source == 'sample' else ('CSV local fornecido pelo operador' if source == 'csv' else 'CryptoDataDownload / Binance BRL'),
        'is_synthetic': source == 'sample',
        'observation_date': prepared.observation_date.date(),
        'forecast_date': prepared.forecast_date.date(),
        'last_close': prepared.last_close,
        'forecast': float(np.mean(future_predictions)),
        'metrics': metrics,
    }

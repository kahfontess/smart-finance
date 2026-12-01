import unittest
import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal, assert_series_equal
from sklearn.model_selection import TimeSeriesSplit
from .data_processing import normalize_frame, prepare_frame, sample_frame
from .prediction import run_experiment


class TemporalPipelineTests(unittest.TestCase):
    def test_next_day_target_and_embargo_prevent_boundary_overlap(self):
        raw = sample_frame()
        data = prepare_frame(raw)
        normalized = normalize_frame(raw)
        self.assertLess(data.train_x.index.max() + pd.Timedelta(days=1), data.test_x.index.min())
        first = data.train_x.index[0]
        self.assertEqual(data.train_y.loc[first], normalized.loc[first + pd.Timedelta(days=1), 'Close'])
        self.assertEqual(data.latest_x['Close'].iloc[0], normalized['Close'].iloc[-1])
        self.assertEqual(data.forecast_date, data.observation_date + pd.Timedelta(days=1))
        for train, validation in TimeSeriesSplit(n_splits=3, gap=1).split(data.train_x):
            self.assertLess(data.train_x.index[train[-1]] + pd.Timedelta(days=1), data.train_x.index[validation[0]])

    def test_changing_future_holdout_prices_does_not_change_training_data(self):
        raw = sample_frame()
        before = prepare_frame(raw)
        mask = pd.to_datetime(raw['Date']) >= before.test_x.index.min()
        raw.loc[mask, ['Open', 'High', 'Low', 'Close']] *= 3
        after = prepare_frame(raw)
        assert_frame_equal(before.train_x, after.train_x)
        assert_series_equal(before.train_y, after.train_y)

    def test_descending_input_is_sorted_and_invalid_data_is_rejected(self):
        frame = sample_frame()
        assert_frame_equal(normalize_frame(frame), normalize_frame(frame.iloc[::-1]))
        with self.assertRaises(ValueError):
            normalize_frame(pd.concat([frame, frame.iloc[[0]]]))
        frame.loc[0, 'Close'] = np.nan
        with self.assertRaises(ValueError):
            normalize_frame(frame)

    def test_experiment_runs_without_network_or_mongo(self):
        result = run_experiment('BTC', source='sample')
        self.assertTrue(result['is_synthetic'])
        self.assertTrue(np.isfinite(result['forecast']))
        self.assertEqual(len(result['metrics']['models']), 3)
        self.assertGreater(result['metrics']['test_rows'], 0)
        self.assertGreaterEqual(result['metrics']['baseline_mae'], 0)

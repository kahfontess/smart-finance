from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit


def tune_all_models(train_x, train_y):
    if len(train_x) < 30:
        raise ValueError('Insufficient training history.')
    candidates = {
        'Linear regression': (LinearRegression(), {'fit_intercept': [True, False]}),
        'Random forest': (RandomForestRegressor(n_estimators=48, random_state=42, n_jobs=1), {'max_depth': [4, 8]}),
        'Gradient boosting': (GradientBoostingRegressor(n_estimators=60, random_state=42), {'max_depth': [2, 3]}),
    }
    models = {}
    for name, (model, parameters) in candidates.items():
        search = GridSearchCV(model, parameters, cv=TimeSeriesSplit(n_splits=3, gap=1), scoring='neg_mean_absolute_error', n_jobs=1, error_score='raise')
        search.fit(train_x, train_y)
        models[name] = search.best_estimator_
    return models

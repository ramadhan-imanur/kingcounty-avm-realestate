"""Orkestrator Pelatihan, Evaluasi, dan Serialisasi Model: KingCounty-AVM (<= 150 LOC)."""

import json
import os
import sys
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
from sklearn.ensemble import (
    HistGradientBoostingRegressor, HistGradientBoostingClassifier,
    RandomForestRegressor, RandomForestClassifier,
)
from sklearn.metrics import (
    r2_score, mean_squared_error, mean_absolute_error,
    mean_absolute_percentage_error, accuracy_score, f1_score,
)
from sklearn.inspection import permutation_importance
from src.clustering import assign_cluster_archetype, train_kmeans_clustering, find_cluster_comparables
from src.evaluation import compute_iaao_metrics, compute_strata_iaao, compute_residual_diagnostics, run_cross_validation
from src.plots import generate_evaluation_plots
from src.web_exporter import export_web_payload

FEATURE_COLS = [
    'SqFtTotLiving', 'SqFtLot', 'Bedrooms', 'TotalBaths', 'Stories',
    'SqFtTotBasement', 'SqFtGarageAttached', 'BldgGrade', 'Condition',
    'PropertyAge', 'IsRenovated', 'Latitude', 'Longitude',
    'IsWaterfront', 'HasView', 'TrafficNoise', 'AirportNoise', 'salesYear',
]


def _benchmark_regressors(X_tr, ylog_tr, X_te, ylog_te, y_te):
    candidates = {
        'OLS Linear Regression': LinearRegression(),
        'Ridge Regression (L2)': Ridge(alpha=10.0),
        'Lasso Regression (L1)': Lasso(alpha=0.0005, max_iter=3000, random_state=42),
        'Elastic Net Regression': ElasticNet(alpha=0.0005, l1_ratio=0.5, max_iter=3000, random_state=42),
        'Decision Tree Regressor': DecisionTreeRegressor(max_depth=12, min_samples_leaf=10, random_state=42),
        'Random Forest Regressor': RandomForestRegressor(n_estimators=100, max_depth=14, n_jobs=-1, random_state=42),
        'HistGradientBoosting Regressor': HistGradientBoostingRegressor(max_iter=250, learning_rate=0.08, random_state=42),
    }
    res, best_r2, best_m, best_n = {}, -1.0, None, ""
    for name, model in candidates.items():
        model.fit(X_tr, ylog_tr)
        pred_log = model.predict(X_te)
        pred_usd = np.exp(pred_log)
        r2 = float(r2_score(ylog_te, pred_log))
        res[name] = {
            'R2_log': round(r2, 4),
            'RMSE_log': round(float(np.sqrt(mean_squared_error(ylog_te, pred_log))), 4),
            'MAPE': round(float(mean_absolute_percentage_error(y_te, pred_usd)) * 100, 2),
            'MAE_dollars': round(float(mean_absolute_error(y_te, pred_usd)), 0),
        }
        if r2 > best_r2:
            best_r2, best_m, best_n = r2, model, name
    return res, best_m, best_n


def _benchmark_classifiers(X_tr, yt_tr, X_te, yt_te):
    candidates = {
        'Decision Tree Classifier': DecisionTreeClassifier(max_depth=10, random_state=42),
        'Random Forest Classifier': RandomForestClassifier(n_estimators=100, max_depth=12, n_jobs=-1, random_state=42),
        'HistGradientBoosting Classifier': HistGradientBoostingClassifier(max_iter=150, learning_rate=0.08, random_state=42),
    }
    res, best_f1, best_c, best_n = {}, -1.0, None, ""
    for name, clf in candidates.items():
        clf.fit(X_tr, yt_tr)
        preds = clf.predict(X_te)
        acc, f1 = float(accuracy_score(yt_te, preds)), float(f1_score(yt_te, preds, average='macro'))
        res[name] = {'accuracy': round(acc * 100, 2), 'macro_f1': round(f1, 4)}
        if f1 > best_f1:
            best_f1, best_c, best_n = f1, clf, name
    return res, best_c, best_n


def run_modeling_pipeline(clean_data_path, models_dir=None, figures_dir=None):
    """Menjalankan pipeline lengkap: regresi, klasifikasi, IAAO, CV, K-Means, dan ekspor web."""
    base_dir = os.path.dirname(os.path.dirname(__file__))
    models_dir = models_dir or os.path.join(base_dir, "models")
    figures_dir = figures_dir or os.path.join(base_dir, "reports", "figures")
    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(figures_dir, exist_ok=True)

    df = pd.read_csv(clean_data_path, dtype={'ZipCode': str}, low_memory=False)
    X, y_price, y_log, y_tier = df[FEATURE_COLS].copy(), df['SalePrice'], np.log(df['SalePrice']), df['PropertyTier']
    X_tr, X_te, _, y_te, ylog_tr, ylog_te, yt_tr, yt_te = train_test_split(
        X, y_price, y_log, y_tier, test_size=0.20, random_state=42, stratify=y_tier
    )

    reg_res, best_reg, best_reg_n = _benchmark_regressors(X_tr, ylog_tr, X_te, ylog_te, y_te)
    clf_res, best_clf, best_clf_n = _benchmark_classifiers(X_tr, yt_tr, X_te, yt_te)
    pred_log_best = best_reg.predict(X_te)
    pred_usd_best = np.exp(pred_log_best)
    tier_preds = best_clf.predict(X_te)

    iaao = compute_iaao_metrics(y_te, pred_usd_best)
    strata = compute_strata_iaao(y_te, pred_usd_best, yt_te)
    diag = compute_residual_diagnostics(ylog_te, pred_log_best)
    cv = run_cross_validation(
        HistGradientBoostingRegressor(max_iter=250, learning_rate=0.08, random_state=42),
        X, y_log, y_price, y_tier, groups=df['ZipCode'], n_splits=5
    )

    km_bundle, df_cl = train_kmeans_clustering(df, n_clusters=6, random_state=42, models_dir=models_dir, figures_dir=figures_dir)
    perm = permutation_importance(best_reg, X_te, ylog_te, n_repeats=5, random_state=42, n_jobs=-1)
    sorted_fi = sorted(zip(FEATURE_COLS, [round(float(v), 5) for v in perm.importances_mean]), key=lambda x: x[1], reverse=True)
    generate_evaluation_plots(y_te, ylog_te, best_reg, best_reg_n, X_te, sorted_fi, yt_te, tier_preds)

    joblib.dump(best_reg, os.path.join(models_dir, "best_valuation_model.joblib"))
    joblib.dump(best_clf, os.path.join(models_dir, "market_tier_classifier.joblib"))

    metadata = {
        'model_name': best_reg_n, 'features': FEATURE_COLS, 'target': 'SalePrice', 'target_transform': 'log',
        'total_clean_samples': int(len(df)), 'metrics_regression': reg_res,
        'metrics_classification': {
            'best_model': best_clf_n, 'accuracy': clf_res[best_clf_n]['accuracy'],
            'macro_f1': clf_res[best_clf_n]['macro_f1'], 'models_comparison': clf_res,
        },
        'iaao_metrics': iaao, 'strata_iaao': strata, 'residual_diagnostics': diag, 'cross_validation': cv,
        'unsupervised_learning': {
            'algorithm': 'K-Means Clustering', 'n_clusters': 6, 'features': ['Latitude', 'Longitude', 'LogPrice'],
            'metrics': km_bundle['metrics'], 'cluster_profiles': km_bundle['cluster_profiles'],
        },
        'feature_importance_ranked': [[k, v] for k, v in sorted_fi],
        'feature_defaults': {c: float(df[c].median()) for c in FEATURE_COLS},
        'zip_price_medians': {str(k): float(v) for k, v in df.groupby('ZipCode')['SalePrice'].median().items()},
        'tiers': ['Entry-Level', 'Mid-Market', 'Luxury'], 'train_samples': int(len(X_tr)), 'test_samples': int(len(X_te)),
    }
    with open(os.path.join(models_dir, "model_metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    web_dir = os.path.join(base_dir, "web")
    if os.path.isdir(os.path.join(web_dir, "partials")):
        export_web_payload(df_cl, metadata, os.path.join(web_dir, "data", "dashboard_payload.json"))
        from src.web_bundler import build_web_bundle
        build_web_bundle(web_dir)
    print(f"Pipeline selesai: {best_reg_n} R2={reg_res[best_reg_n]['R2_log']}, COD={iaao['cod_pct']}%, 5F-CV={cv['stratified_5fold_r2_mean']}")
    return metadata


if __name__ == "__main__":
    from src.utils import resolve_dataset_path

    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_modeling_pipeline(resolve_dataset_path("clean", base))

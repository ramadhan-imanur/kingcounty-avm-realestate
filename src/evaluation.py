"""
Modul Evaluasi Profesional & Kepatuhan IAAO/USPAP: KingCounty-AVM
Menghitung metrik IAAO (Median Ratio, COD, PRD, PRB), 5-Fold Stratified CV,
Spatial GroupKFold CV (ZipCode), kuantil residual konformal (P10/P90),
serta diagnostik residual (skewness, kurtosis, Jarque-Bera, Breusch-Pagan).
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, GroupKFold
from sklearn.metrics import r2_score, mean_absolute_percentage_error


def compute_iaao_metrics(y_true, y_pred):
    """Menghitung metrik standar penilaian massal IAAO pada data uji."""
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    ratios = y_p / np.maximum(1.0, y_t)

    median_ratio = float(np.median(ratios))
    mean_ratio = float(np.mean(ratios))
    weighted_mean = float(np.sum(y_p) / np.maximum(1.0, np.sum(y_t)))

    cod = float(100.0 * np.mean(np.abs(ratios - median_ratio)) / max(1e-9, median_ratio))
    prd = float(mean_ratio / max(1e-9, weighted_mean))

    # IAAO PRB: regresi (ratio - median_ratio) / median_ratio terhadap ln(0.5*(y_t + y_p/median_ratio))/ln(2)
    value_proxy = 0.5 * (y_t + (y_p / max(1e-9, median_ratio)))
    x_prb = np.log(np.maximum(1.0, value_proxy)) / np.log(2.0)
    y_prb = (ratios - median_ratio) / max(1e-9, median_ratio)
    slope, _, _, _, _ = stats.linregress(x_prb, y_prb)

    abs_pct_err = np.abs(y_p - y_t) / np.maximum(1.0, y_t)
    within_10 = float(np.mean(abs_pct_err <= 0.10) * 100.0)
    within_15 = float(np.mean(abs_pct_err <= 0.15) * 100.0)
    within_20 = float(np.mean(abs_pct_err <= 0.20) * 100.0)

    # Kuantil empiris rasio y_true / y_pred untuk selang kepercayaan P10-P90 (80% / 90% konformal)
    inv_ratios = y_t / np.maximum(1.0, y_p)
    p10_mult = float(np.quantile(inv_ratios, 0.10))
    p90_mult = float(np.quantile(inv_ratios, 0.90))
    p05_mult = float(np.quantile(inv_ratios, 0.05))
    p95_mult = float(np.quantile(inv_ratios, 0.95))

    return {
        'median_ratio': round(median_ratio, 4),
        'cod_pct': round(cod, 2),
        'prd': round(prd, 4),
        'prb': round(float(slope), 4),
        'within_10pct': round(within_10, 2),
        'within_15pct': round(within_15, 2),
        'within_20pct': round(within_20, 2),
        'p10_multiplier': round(p10_mult, 4),
        'p90_multiplier': round(p90_mult, 4),
        'p05_multiplier': round(p05_mult, 4),
        'p95_multiplier': round(p95_mult, 4),
        'iaao_ratio_pass': 0.90 <= median_ratio <= 1.10,
        'iaao_cod_pass': cod <= 15.0,
        'iaao_prd_pass': 0.98 <= prd <= 1.03,
        'iaao_prb_pass': -0.05 <= float(slope) <= 0.05,
    }


def compute_strata_iaao(y_true, y_pred, tiers):
    """Menghitung metrik IAAO per strata harga (Entry-Level, Mid-Market, Luxury)."""
    rows = []
    tier_series = pd.Series(tiers).reset_index(drop=True)
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    for label in ['Entry-Level', 'Mid-Market', 'Luxury']:
        mask = (tier_series == label).values
        if mask.sum() == 0:
            continue
        m = compute_iaao_metrics(y_t[mask], y_p[mask])
        mape = float(mean_absolute_percentage_error(y_t[mask], y_p[mask]) * 100.0)
        rows.append({
            'tier': label,
            'count': int(mask.sum()),
            'median_ratio': m['median_ratio'],
            'cod_pct': m['cod_pct'],
            'prd': m['prd'],
            'mape_pct': round(mape, 2),
        })
    return rows


def compute_residual_diagnostics(y_log_true, y_log_pred):
    """Menghitung diagnostik residual logaritmik (normalitas, bias, heteroskedastisitas)."""
    resid = np.asarray(y_log_true, dtype=float) - np.asarray(y_log_pred, dtype=float)
    jb_stat, jb_p = stats.jarque_bera(resid)
    # Uji heteroskedastisitas sederhana ala Breusch-Pagan (resid^2 vs fitted)
    r_val, bp_p = stats.pearsonr(np.asarray(y_log_pred, dtype=float), resid ** 2)
    duan_smearing = float(np.mean(np.exp(resid)))
    return {
        'residual_mean': round(float(np.mean(resid)), 5),
        'residual_std': round(float(np.std(resid)), 4),
        'skewness': round(float(stats.skew(resid)), 4),
        'kurtosis_excess': round(float(stats.kurtosis(resid)), 4),
        'jarque_bera_stat': round(float(jb_stat), 2),
        'jarque_bera_p': round(float(jb_p), 6),
        'bp_corr_r2': round(float(r_val ** 2), 5),
        'bp_p_value': round(float(bp_p), 6),
        'duan_smearing_factor': round(duan_smearing, 5),
    }


def run_cross_validation(estimator, X, y_log, y_price, y_tier, groups=None, n_splits=5):
    """Menjalankan 5-Fold Stratified CV dan 5-Fold Spatial GroupKFold (ZipCode)."""
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    r2_scores, mape_scores = [], []
    for tr_idx, va_idx in skf.split(X, y_tier):
        est = clone(estimator)
        est.fit(X.iloc[tr_idx], y_log.iloc[tr_idx])
        pred_log = est.predict(X.iloc[va_idx])
        r2_scores.append(r2_score(y_log.iloc[va_idx], pred_log))
        mape_scores.append(mean_absolute_percentage_error(y_price.iloc[va_idx], np.exp(pred_log)) * 100.0)

    result = {
        'stratified_5fold_r2_mean': round(float(np.mean(r2_scores)), 4),
        'stratified_5fold_r2_std': round(float(np.std(r2_scores)), 4),
        'stratified_5fold_mape_mean': round(float(np.mean(mape_scores)), 2),
        'stratified_5fold_mape_std': round(float(np.std(mape_scores)), 2),
    }

    if groups is not None:
        gkf = GroupKFold(n_splits=n_splits)
        sp_r2, sp_mape = [], []
        for tr_idx, va_idx in gkf.split(X, y_log, groups=groups):
            est = clone(estimator)
            est.fit(X.iloc[tr_idx], y_log.iloc[tr_idx])
            pred_log = est.predict(X.iloc[va_idx])
            sp_r2.append(r2_score(y_log.iloc[va_idx], pred_log))
            sp_mape.append(mean_absolute_percentage_error(y_price.iloc[va_idx], np.exp(pred_log)) * 100.0)
        result['spatial_group_5fold_r2_mean'] = round(float(np.mean(sp_r2)), 4)
        result['spatial_group_5fold_r2_std'] = round(float(np.std(sp_r2)), 4)
        result['spatial_group_5fold_mape_mean'] = round(float(np.mean(sp_mape)), 2)

    return result

"""Tampilan Kualitas & Audit Model (Institutional Model Audit Report)."""

import pandas as pd
import streamlit as st

from components import build_importance_chart, build_model_comparison_chart
from config import localize_tier
from theme import format_usd, get_tokens, render_badge, render_semantic_table


def _render_iaao_card(col, key: str, label: str, value: str, standard: str, passed: bool) -> None:
    """Merender kartu indikator IAAO dengan status lulus/gagal jujur (warna + teks)."""
    with col:
        with st.container(border=True, key=key):
            st.metric(label, value, delta=standard, delta_color="off", delta_arrow="off")
            if passed:
                render_badge("Lulus Standar IAAO", tone="pass")
            else:
                render_badge("Di Luar Ambang IAAO", tone="warn")


def render_methodology(metadata=None, kmeans_data=None, tokens=None):
    """Merender laporan audit model dan validasi ekonometrika dari metadata riil."""
    tokens = tokens or get_tokens("light")
    st.title("Audit Evaluasi Model & Validasi Ekonometrika")
    st.caption("Seluruh metrik dibaca langsung dari artefak pelatihan models/model_metadata.json.")

    if not metadata:
        st.error("Metadata model tidak ditemukan. Jalankan `python -m src.modeling` terlebih dahulu.")
        return

    best_name = metadata["model_name"]
    best_reg = metadata["metrics_regression"][best_name]
    iaao = metadata.get("iaao_metrics", {})
    cv = metadata.get("cross_validation", {})
    diag = metadata.get("residual_diagnostics", {})
    clf_meta = metadata.get("metrics_classification", {})

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Dataset Bersih", f"{metadata.get('total_clean_samples', 0):,}", delta=f"Train {metadata['train_samples']:,} / Test {metadata['test_samples']:,}", delta_color="off", delta_arrow="off", border=True)
    m2.metric("Holdout R2 (Log)", f"{best_reg['R2_log']:.4f}", delta=f"MAPE {best_reg['MAPE']:.2f}% | MAE ${best_reg['MAE_dollars']/1000:.1f}k", delta_color="off", delta_arrow="off", border=True)
    m3.metric("5-Fold Stratified CV R2", f"{cv.get('stratified_5fold_r2_mean', 0):.4f}", delta=f"+/- {cv.get('stratified_5fold_r2_std', 0):.4f}", delta_color="off", delta_arrow="off", border=True)
    m4.metric("Spatial GroupKFold R2", f"{cv.get('spatial_group_5fold_r2_mean', 0):.4f}", delta=f"MAPE {cv.get('spatial_group_5fold_mape_mean', 0):.2f}% (antar-ZIP)", delta_color="off", delta_arrow="off", border=True)

    st.divider()
    t_iaao, t_models, t_strata, t_cluster = st.tabs([
        "1. Kepatuhan IAAO",
        "2. Komparasi Model",
        "3. Strata & Residual",
        "4. Klaster & Kepentingan Fitur",
    ])

    with t_iaao:
        st.header("Indikator Kepatuhan Penilaian Massal (IAAO Core)")
        c1, c2, c3, c4 = st.columns(4)
        _render_iaao_card(c1, "kc_card_iaao_0", "Median Ratio", f"{iaao.get('median_ratio', 0):.4f}", "Standar: 0.90-1.10", bool(iaao.get("iaao_ratio_pass", True)))
        _render_iaao_card(c2, "kc_card_iaao_1", "COD (Dispersion)", f"{iaao.get('cod_pct', 0):.2f}%", "Standar: <= 15.0%", bool(iaao.get("iaao_cod_pass", True)))
        _render_iaao_card(c3, "kc_card_iaao_2", "PRD (Vertical Equity)", f"{iaao.get('prd', 0):.4f}", "Standar: 0.98-1.03", bool(iaao.get("iaao_prd_pass", False)))
        _render_iaao_card(c4, "kc_card_iaao_3", "PRB (Price-Related Bias)", f"{iaao.get('prb', 0):.4f}", "Standar: -0.05 s/d +0.05", bool(iaao.get("iaao_prb_pass", False)))
        st.caption(
            f"Proporsi prediksi dalam toleransi galat: <=10% ({iaao.get('within_10pct', 0):.1f}%), "
            f"<=15% ({iaao.get('within_15pct', 0):.1f}%), <=20% ({iaao.get('within_20pct', 0):.1f}%). "
            f"Duan Smearing Factor: {diag.get('duan_smearing_factor', 1.0):.4f}."
        )

    with t_models:
        st.header("Scorecard 7 Model Regresi & 3 Model Klasifikasi")
        st.plotly_chart(build_model_comparison_chart(metadata["metrics_regression"], best_name, tokens), width="stretch", theme=None)
        st.subheader("Perbandingan Model Regresi")
        reg_rows = [
            {
                "Model Regresi": name, "R2 (Log)": f"{v['R2_log']:.4f}",
                "RMSE (Log)": f"{v['RMSE_log']:.4f}", "MAPE": f"{v['MAPE']:.2f}%",
                "MAE": format_usd(v["MAE_dollars"]),
                "Status": "Produksi" if name == best_name else "Pembanding",
            }
            for name, v in metadata["metrics_regression"].items()
        ]
        render_semantic_table(pd.DataFrame(reg_rows))

        if clf_meta.get("models_comparison"):
            st.subheader("Perbandingan Model Klasifikasi Tier")
            clf_rows = [
                {
                    "Model Klasifikasi": name, "Akurasi": f"{v['accuracy']:.2f}%",
                    "Macro F1": f"{v['macro_f1']:.4f}",
                    "Status": "Produksi" if name == clf_meta.get("best_model") else "Pembanding",
                }
                for name, v in clf_meta["models_comparison"].items()
            ]
            render_semantic_table(pd.DataFrame(clf_rows))

    with t_strata:
        st.header("Kepatuhan IAAO per Strata Harga")
        strata = metadata.get("strata_iaao", [])
        if strata:
            render_semantic_table(pd.DataFrame([
                {
                    "Strata": localize_tier(s["tier"]), "Unit Uji": f"{s['count']:,}",
                    "Median Ratio": f"{s['median_ratio']:.4f}", "COD": f"{s['cod_pct']:.2f}%",
                    "PRD": f"{s['prd']:.4f}", "MAPE": f"{s['mape_pct']:.2f}%",
                }
                for s in strata
            ]))
        st.subheader("Diagnostik Residual Logaritmik")
        render_semantic_table(pd.DataFrame([
            {"Statistik": "Mean Residual (log)", "Nilai": f"{diag.get('residual_mean', 0):.5f}"},
            {"Statistik": "Std Residual (log)", "Nilai": f"{diag.get('residual_std', 0):.4f}"},
            {"Statistik": "Skewness / Excess Kurtosis", "Nilai": f"{diag.get('skewness', 0):.3f} / {diag.get('kurtosis_excess', 0):.3f}"},
            {"Statistik": "Jarque-Bera (p-value)", "Nilai": f"{diag.get('jarque_bera_stat', 0):.2f} (p={diag.get('jarque_bera_p', 0):.4g})"},
            {"Statistik": "Breusch-Pagan Proxy (p-value)", "Nilai": f"R2={diag.get('bp_corr_r2', 0):.5f} (p={diag.get('bp_p_value', 0):.4g})"},
        ]))

    with t_cluster:
        st.header("K-Means Mikro-Pasar (k=6)")
        km = metadata.get("unsupervised_learning", {})
        km_m = km.get("metrics", {})
        st.caption(
            f"Inertia: {km_m.get('inertia', 0):,.1f} | Silhouette: {km_m.get('silhouette', 0):.4f} | "
            f"Calinski-Harabasz: {km_m.get('calinski_harabasz', 0):,.1f} | Davies-Bouldin: {km_m.get('davies_bouldin', 0):.4f}"
        )
        render_semantic_table(pd.DataFrame([
            {
                "ID": p["cluster_id"], "Arketipe Mikro-Pasar": p["archetype"],
                "Unit (Pangsa)": f"{p['property_count']:,} ({p['market_share_pct']}%)",
                "Median Harga": format_usd(p["median_price"]),
            }
            for p in km.get("cluster_profiles", [])
        ]))

        st.subheader("Top 10 Permutation Importance")
        st.caption("Penurunan R2 pada holdout test set saat tiap fitur diacak (5 pengulangan).")
        fi = metadata.get("feature_importance_ranked", [])[:10]
        st.plotly_chart(build_importance_chart(fi, tokens), width="stretch", theme=None)
        render_semantic_table(pd.DataFrame([
            {"Peringkat": i + 1, "Fitur": name, "Penurunan R2": f"{score:.5f}"}
            for i, (name, score) in enumerate(fi)
        ]))

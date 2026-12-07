"""KingCounty-AVM Streamlit Entrypoint (< 80 LOC, dual-theme Terang/Gelap, bebas emoji)."""

import os
import sys
import streamlit as st
from PIL import Image

APP_DIR = os.path.dirname(os.path.abspath(__file__))
for p in (APP_DIR, os.path.dirname(APP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import get_zip_coordinates, load_clean_data_sample, load_kmeans_data, load_models_and_metadata
from theme import inject_theme_css, render_theme_toggle
from views import render_explorer, render_methodology, render_simulator, render_valuator

icon_path = os.path.join(APP_DIR, "assets", "icon.png")
app_icon = Image.open(icon_path) if os.path.exists(icon_path) else None

st.set_page_config(
    page_title="KingCounty-AVM | Valuasi Properti & Analisis Spasial",
    page_icon=app_icon,
    layout="wide",
    initial_sidebar_state="expanded",
)
if os.path.exists(icon_path):
    st.logo(icon_path, size="large")

reg_model, clf_model, metadata = load_models_and_metadata()
kmeans_data = load_kmeans_data()
clean_df = load_clean_data_sample()
zip_coords, all_zipcodes = get_zip_coordinates(clean_df)

best_name = metadata["model_name"]
best_reg = metadata["metrics_regression"][best_name]
iaao, cv = metadata.get("iaao_metrics", {}), metadata.get("cross_validation", {})

NAV_ITEMS = (
    "Kalkulator Nilai (Smart Valuator)",
    "Jelajah Pasar (Market Explorer)",
    "Simulasi Renovasi (Renovation ROI)",
    "Kualitas & Audit (Model Audit Report)",
)

with st.sidebar:
    st.markdown("**KingCounty-AVM**")
    st.caption("Sistem Valuasi Properti & Riset Spasial")
    theme_mode = render_theme_toggle()
    tokens = inject_theme_css(theme_mode)
    st.divider()
    app_mode = st.radio("Menu Navigasi Utama", list(NAV_ITEMS), index=0)
    st.divider()
    with st.container(border=True, key="kc_card_sidebar_meta"):
        st.markdown("**Ringkasan Model Produksi**")
        st.caption(best_name)
        st.markdown(
            f"- Holdout R2 (Log): **{best_reg['R2_log']:.4f}** (MAPE {best_reg['MAPE']:.2f}%)\n"
            f"- 5-Fold CV R2: **{cv.get('stratified_5fold_r2_mean', 0):.4f}** "
            f"(+/- {cv.get('stratified_5fold_r2_std', 0):.4f})\n"
            f"- IAAO COD / PRD: **{iaao.get('cod_pct', 0):.2f}%** / **{iaao.get('prd', 1):.4f}**\n"
            f"- Dataset Bersih: **{len(clean_df):,}** transaksi (k = 6)"
        )

if app_mode == NAV_ITEMS[0]:
    render_valuator(reg_model, clf_model, metadata, zip_coords, all_zipcodes, kmeans_data, clean_df, tokens)
elif app_mode == NAV_ITEMS[1]:
    render_explorer(clean_df, tokens)
elif app_mode == NAV_ITEMS[2]:
    render_simulator(reg_model, metadata, zip_coords, all_zipcodes, tokens)
elif app_mode == NAV_ITEMS[3]:
    render_methodology(metadata, kmeans_data, tokens)

"""Tampilan Kalkulator Nilai Properti Cerdas (Smart AVM Valuator)."""

import numpy as np
import pandas as pd
import streamlit as st

from components import build_contribution_chart
from config import assign_kmeans_cluster, compute_local_feature_contributions, localize_tier
from src.clustering import find_cluster_comparables
from theme import format_usd, get_tokens, render_badge, render_semantic_table

GRADE_DESC = {
    4: "Sangat Sederhana", 5: "Standar Minimum", 6: "Di Bawah Rata-rata",
    7: "Standar Rata-rata", 8: "Di Atas Rata-rata", 9: "Kualitas Baik",
    10: "Premium", 11: "Kustom Eksekutif", 12: "Arsitektur Kustom Mewah", 13: "Estate Super Mewah",
}
BATH_HELP = (
    "Jumlah kamar mandi mengikuti standar properti AS: "
    "1.0 = full bath (toilet, wastafel, shower/bathtub); "
    "0.75 = three-quarter bath (toilet, wastafel, shower); "
    "0.5 = half bath (toilet & wastafel); 0.25 = toilet saja."
)


def _render_inputs(all_zipcodes, zip_medians, ref_year):
    """Merender formulir spesifikasi properti dengan hierarki dan grid seimbang."""
    with st.container(border=True, key="kc_card_val_in"):
        st.header("Spesifikasi Properti")

        st.subheader("1. Lokasi & Luas Bangunan")
        selected_zip = st.selectbox(
            "Kode Pos Wilayah (King County)",
            options=all_zipcodes,
            index=all_zipcodes.index("98004") if "98004" in all_zipcodes else 0,
            format_func=lambda z: f"{z} (Median {format_usd(zip_medians.get(z, 450000))})",
        )
        sqft_living = st.slider("Luas Bangunan (sq.ft)", 500, 7500, 2450, 50)
        st.caption(f"Setara sekitar {sqft_living * 0.0929:,.0f} m² luas hunian.")

        st.subheader("2. Kualitas Bangunan & Kondisi")
        bldg_grade = st.slider("Grade Kualitas Konstruksi (4-13)", 4, 13, 8)
        st.caption(f"Grade {bldg_grade}: {GRADE_DESC.get(bldg_grade, 'Standar')}.")
        c_k1, c_k2 = st.columns(2)
        condition = c_k1.select_slider("Kondisi Pemeliharaan (1-5)", options=[1, 2, 3, 4, 5], value=3)
        has_view = c_k2.toggle("Memiliki Pemandangan (View)", value=False)

        st.subheader("3. Tata Ruang & Fasilitas")
        r1, r2 = st.columns(2)
        bedrooms = r1.number_input("Jumlah Kamar Tidur", 1, 9, 4, step=1)
        bathrooms = r2.number_input("Jumlah Kamar Mandi", 1.0, 7.0, 2.5, step=0.25, help=BATH_HELP)
        r3, r4 = st.columns(2)
        stories = r3.selectbox("Jumlah Lantai", [1.0, 1.5, 2.0, 2.5, 3.0], index=2)
        yr_built = r4.number_input("Tahun Bangun", 1900, max(2025, ref_year), min(1995, ref_year), step=1)

        sqft_lot = st.number_input("Luas Tanah / Lahan (sq.ft)", 1000, 100000, 7500, step=500)
        st.caption(f"Setara sekitar {sqft_lot * 0.0929:,.0f} m² luas lahan.")

        w1, w2 = st.columns(2)
        is_waterfront = w1.toggle("Akses Tepi Air (Waterfront)", value=False)
        is_renovated = w2.toggle("Pernah Direnovasi", value=False)

    return {
        "zip": selected_zip, "sqft_living": sqft_living, "bldg_grade": bldg_grade,
        "condition": condition, "has_view": has_view, "bedrooms": bedrooms,
        "bathrooms": bathrooms, "stories": stories, "yr_built": yr_built,
        "sqft_lot": sqft_lot, "is_waterfront": is_waterfront, "is_renovated": is_renovated,
    }


def render_valuator(
    reg_model, clf_model, metadata, zip_coords, all_zipcodes,
    kmeans_data=None, clean_df=None, tokens=None,
):
    """Merender halaman kalkulator valuasi berbasis model produksi dan pembanding empiris."""
    tokens = tokens or get_tokens("light")
    st.title("Kalkulator Nilai Properti Cerdas")
    st.caption("Estimasi nilai pasar wajar King County dengan selang konformal P10-P90, klaster K-Means, dan pembanding empiris.")

    zip_medians, defaults = metadata.get("zip_price_medians", {}), metadata["feature_defaults"]
    ref_year = int(round(defaults.get("salesYear", 2015)))

    col_input, col_output = st.columns([1, 1], gap="large")
    with col_input:
        inp = _render_inputs(all_zipcodes, zip_medians, ref_year)

    lat = zip_coords.get(inp["zip"], {}).get("Latitude", defaults["Latitude"])
    lon = zip_coords.get(inp["zip"], {}).get("Longitude", defaults["Longitude"])
    row = {
        **defaults,
        "SqFtTotLiving": inp["sqft_living"], "SqFtLot": inp["sqft_lot"],
        "Bedrooms": inp["bedrooms"], "TotalBaths": inp["bathrooms"],
        "Stories": inp["stories"], "BldgGrade": inp["bldg_grade"],
        "Condition": inp["condition"], "PropertyAge": max(0, ref_year - int(inp["yr_built"])),
        "IsRenovated": int(inp["is_renovated"]), "Latitude": lat, "Longitude": lon,
        "IsWaterfront": int(inp["is_waterfront"]), "HasView": int(inp["has_view"]), "salesYear": ref_year,
    }
    input_df = pd.DataFrame([row])[metadata["features"]]

    estimated_price = float(np.exp(reg_model.predict(input_df)[0]))
    raw_tier = str(clf_model.predict(input_df)[0])
    predicted_tier = localize_tier(raw_tier)
    iaao = metadata.get("iaao_metrics", {})
    lower_bound = estimated_price * iaao.get("p10_multiplier", 0.85)
    upper_bound = estimated_price * iaao.get("p90_multiplier", 1.18)
    best_mape = metadata["metrics_regression"][metadata["model_name"]]["MAPE"]
    cluster_id, cluster_name = assign_kmeans_cluster(kmeans_data, lat, lon, estimated_price)

    with col_output:
        with st.container(border=True, key="kc_card_val_out"):
            st.header("Hasil Valuasi")
            render_badge(f"Model Produksi: {metadata['model_name']}", tone="pass")
            st.metric(
                "Estimasi Nilai Pasar Wajar", format_usd(estimated_price),
                delta=f"{format_usd(estimated_price / inp['sqft_living'])} / sq.ft",
                delta_color="off", delta_arrow="off", border=True,
            )
            st.caption(f"Konversi indikatif: ~Rp {estimated_price * 16000 / 1e9:,.2f} Miliar (kurs acuan Rp16.000/USD).")

            b1, b2 = st.columns(2)
            b1.metric("Batas Bawah (P10)", format_usd(lower_bound), delta="Persentil 10", delta_color="off", delta_arrow="off", border=True)
            b2.metric("Batas Atas (P90)", format_usd(upper_bound), delta="Persentil 90", delta_color="off", delta_arrow="off", border=True)

            s1, s2 = st.columns(2)
            s1.metric("Holdout MAPE", f"{best_mape:.2f}%", delta="Galat uji holdout", delta_color="off", delta_arrow="off", border=True)
            s2.metric("Segmen Pasar", predicted_tier, delta=f"Strata {raw_tier}", delta_color="off", delta_arrow="off", border=True)
            st.info(f"Klaster K-Means (k=6): Klaster {cluster_id} — {cluster_name}")

        with st.container(border=True, key="kc_card_val_contrib"):
            st.subheader("Kontribusi Fitur Lokal")
            st.caption("Selisih prediksi saat tiap kelompok fitur dibandingkan terhadap profil median King County.")
            contribs = compute_local_feature_contributions(reg_model, input_df, metadata)
            st.plotly_chart(build_contribution_chart(contribs, tokens), width="stretch", theme=None)
            with st.expander("Tabel Rincian Dampak Marginal", expanded=False):
                render_semantic_table(pd.DataFrame([
                    {"Kelompok Fitur": r["Kelompok Fitur"], "Dampak Marginal": format_usd(r["Dampak Marginal ($)"], signed=True)}
                    for r in contribs
                ]))

        if clean_df is not None and kmeans_data is not None:
            with st.expander("Properti Pembanding Empiris Terdekat (Klaster Sama)", expanded=False):
                _, comps = find_cluster_comparables(clean_df, lat, lon, estimated_price, kmeans_bundle=kmeans_data, n_comps=3)
                for idx, (col_ui, (_, comp)) in enumerate(zip(st.columns(len(comps)), comps.iterrows())):
                    with col_ui:
                        with st.container(border=True, key=f"kc_card_comp_{idx}"):
                            st.caption(f"Kemiripan {comp['MatchScore']:.1f}% | ZIP {comp['ZipCode']}")
                            st.markdown(f"**{str(comp.get('DistrictName', 'King County')).title()}**")
                            st.markdown(f"**{format_usd(comp['SalePrice'])}**")
                            st.caption(f"{int(comp['Bedrooms'])} KT | {comp['TotalBaths']:.2f} KM | {int(comp['SqFtTotLiving']):,} sq.ft")

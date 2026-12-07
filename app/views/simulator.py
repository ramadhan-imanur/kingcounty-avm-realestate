"""Tampilan Simulasi Renovasi & Nilai Tambah Properti (Renovation ROI Simulator)."""

import numpy as np
import pandas as pd
import streamlit as st

from components import build_renovation_roi_chart
from theme import format_usd, get_tokens, render_semantic_table

RENOVATION_PACKAGES = [
    {"id": "bath", "name": "Tambah 1 Kamar Mandi Penuh", "cost": 24000, "delta": {"TotalBaths": 1.0, "IsRenovated": 1}, "default": False},
    {"id": "condition", "name": "Peremajaan Kondisi & Dapur (+1 Kondisi)", "cost": 48000, "delta": {"Condition": 1, "IsRenovated": 1}, "default": True},
    {"id": "living", "name": "Ekspansi Ruang Hunian (+400 sq.ft)", "cost": 56000, "delta": {"SqFtTotLiving": 400, "IsRenovated": 1}, "default": False},
    {"id": "basement", "name": "Penambahan Ruang Bawah Tanah (+500 sq.ft)", "cost": 36000, "delta": {"SqFtTotBasement": 500, "IsRenovated": 1}, "default": False},
    {"id": "grade", "name": "Peningkatan Grade Arsitektural (+1 Tingkat)", "cost": 65000, "delta": {"BldgGrade": 1, "IsRenovated": 1}, "default": False},
    {"id": "garage", "name": "Ekspansi Garasi Terpasang (+250 sq.ft)", "cost": 20000, "delta": {"SqFtGarageAttached": 250, "IsRenovated": 1}, "default": False},
]


def _predict_row(reg_model, features, row_dict):
    df_row = pd.DataFrame([row_dict])[features]
    return float(np.exp(reg_model.predict(df_row)[0]))


def _apply_delta(row_dict, delta):
    updated = dict(row_dict)
    for k, v in delta.items():
        if k == "IsRenovated":
            updated[k] = 1
        elif k == "BldgGrade":
            updated[k] = min(13, updated[k] + v)
        elif k == "Condition":
            updated[k] = min(5, updated[k] + v)
        else:
            updated[k] = updated[k] + v
    return updated


def render_simulator(reg_model=None, metadata=None, zip_coords=None, all_zipcodes=None, tokens=None):
    """Merender halaman simulasi renovasi berbasis kontrafaktual model ML."""
    tokens = tokens or get_tokens("light")
    st.title("Simulasi Renovasi & Nilai Tambah Properti")
    st.caption("Uji skenario peningkatan fitur fisik langsung menggunakan model HistGradientBoosting terhadap estimasi biaya modal.")

    defaults = metadata["feature_defaults"]
    features = metadata["features"]
    ref_year = int(round(defaults.get("salesYear", 2015)))

    with st.container(border=True, key="kc_card_sim_base"):
        st.header("Profil Awal Properti")
        p1, p2, p3, p4 = st.columns(4)
        sel_zip = p1.selectbox("Kode Pos", all_zipcodes, index=all_zipcodes.index("98004") if "98004" in all_zipcodes else 0)
        base_sqft = p2.number_input("Luas Awal (sq.ft)", 600, 6500, 2100, step=50)
        base_grade = p3.slider("Grade Awal (4-11)", 4, 11, 7)
        base_cond = p4.select_slider("Kondisi Awal (1-4)", options=[1, 2, 3, 4], value=3)

    lat = zip_coords.get(sel_zip, {}).get("Latitude", defaults["Latitude"])
    lon = zip_coords.get(sel_zip, {}).get("Longitude", defaults["Longitude"])
    base_row = dict(defaults)
    base_row.update({
        "SqFtTotLiving": base_sqft, "BldgGrade": base_grade, "Condition": base_cond,
        "IsRenovated": 0, "Latitude": lat, "Longitude": lon, "salesYear": ref_year,
    })
    val_pre = _predict_row(reg_model, features, base_row)

    col_opt, col_res = st.columns([1, 1], gap="large")
    selected_ids = set()
    post_row = dict(base_row)
    total_cost = 0

    with col_opt:
        with st.container(border=True, key="kc_card_sim_opt"):
            st.header("Paket Renovasi")
            st.caption("Centang satu atau lebih paket untuk melihat efek gabungan kontrafaktual.")
            for pkg in RENOVATION_PACKAGES:
                checked = st.checkbox(
                    f"{pkg['name']} (Biaya ~{format_usd(pkg['cost'])})",
                    value=pkg["default"],
                    key=f"sim_{pkg['id']}",
                )
                if checked:
                    selected_ids.add(pkg["id"])
                    total_cost += pkg["cost"]
                    post_row = _apply_delta(post_row, pkg["delta"])

    val_post = _predict_row(reg_model, features, post_row)
    val_gain = val_post - val_pre
    net_profit = val_gain - total_cost
    gross_roi = (val_gain / total_cost * 100.0) if total_cost > 0 else 0.0

    with col_res:
        with st.container(border=True, key="kc_card_sim_res"):
            st.header("Proyeksi Nilai")
            st.caption("Perbandingan estimasi nilai sebelum dan sesudah paket renovasi terpilih.")
            m1, m2 = st.columns(2)
            m1.metric("Valuasi Pra-Renovasi", format_usd(val_pre), border=True)
            m2.metric("Valuasi Pasca-Renovasi", format_usd(val_post), delta=format_usd(val_gain, signed=True), border=True)
            m3, m4 = st.columns(2)
            m3.metric("Total Biaya Modal", format_usd(total_cost), border=True)
            m4.metric(
                "Laba Bersih / Gross ROI",
                format_usd(net_profit, signed=True),
                delta=f"{gross_roi:.1f}% Gross ROI" if total_cost > 0 else "Belum ada paket",
                delta_color="normal" if total_cost > 0 else "off",
                delta_arrow="auto" if total_cost > 0 else "off",
                border=True,
            )
            st.info(
                "Kenaikan nilai dihitung secara non-linear dari selisih prediksi HistGradientBoosting "
                "untuk profil properti sebelum dan sesudah renovasi pada kode pos terpilih."
            )

    st.divider()
    with st.container(border=True, key="kc_card_sim_table"):
        st.header("Perbandingan Individual Seluruh Paket (Ceteris Paribus)")
        st.caption("Dampak masing-masing paket apabila diterapkan secara terpisah terhadap profil awal.")
        chart_rows, table_rows = [], []
        for pkg in RENOVATION_PACKAGES:
            gain_i = _predict_row(reg_model, features, _apply_delta(base_row, pkg["delta"])) - val_pre
            roi_i = (gain_i / pkg["cost"] * 100.0) if pkg["cost"] > 0 else 0.0
            chart_rows.append({"Paket": pkg["name"], "Biaya": pkg["cost"], "Dampak": gain_i})
            table_rows.append({
                "Status": "Dipilih" if pkg["id"] in selected_ids else "Opsi",
                "Paket Renovasi": pkg["name"],
                "Estimasi Biaya": format_usd(pkg["cost"]),
                "Dampak Nilai ML": format_usd(gain_i, signed=True),
                "Gross ROI": f"{roi_i:.1f}%",
            })
        st.plotly_chart(build_renovation_roi_chart(chart_rows, tokens), width="stretch", theme=None)
        render_semantic_table(pd.DataFrame(table_rows))

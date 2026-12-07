"""Tampilan Jelajah Pasar & Sebaran Spasial (Market Explorer)."""

import pandas as pd
import streamlit as st

from components import build_spatial_map
from config import TIER_RAW_MAP, localize_tier
from theme import format_usd, get_tokens, render_semantic_table


def render_explorer(clean_df, tokens=None):
    """Merender halaman penjelajah pasar dan sebaran spasial King County."""
    tokens = tokens or get_tokens("light")
    st.title("Jelajah Pasar & Sebaran Spasial")
    st.caption("Sebaran transaksi terverifikasi, distribusi harga per sq.ft, dan komparasi submarket aktual.")

    ppsf = (
        clean_df["PricePerSqFt"].median()
        if "PricePerSqFt" in clean_df.columns
        else (clean_df["SalePrice"] / clean_df["SqFtTotLiving"]).median()
    )
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Transaksi Bersih", f"{len(clean_df):,}", delta="Harga >= $50,000", delta_color="off", delta_arrow="off", border=True)
    k2.metric("Median Harga Pasar", format_usd(clean_df["SalePrice"].median()), delta="Wilayah King County", delta_color="off", delta_arrow="off", border=True)
    k3.metric("Median Harga / sq.ft", format_usd(ppsf), delta="Data aktual", delta_color="off", delta_arrow="off", border=True)
    k4.metric("Median Luas Bangunan", f"{clean_df['SqFtTotLiving'].median():,.0f} sq.ft", delta=f"Lahan: {clean_df['SqFtLot'].median():,.0f} sq.ft", delta_color="off", delta_arrow="off", border=True)

    st.divider()
    with st.container(border=True, key="kc_card_exp_filter"):
        st.header("Filter & Parameter Penjelajahan")
        f1, f2, f3, f4 = st.columns([3, 3, 3, 2])
        raw_tiers = [t for t in ["Entry-Level", "Mid-Market", "Luxury"] if t in clean_df["PropertyTier"].values]
        tier_labels = [localize_tier(t) for t in raw_tiers]
        sel_tier_labels = f1.multiselect("Strata Nilai (Tier)", tier_labels, default=tier_labels)
        sel_tiers = [TIER_RAW_MAP.get(lbl, lbl) for lbl in sel_tier_labels]

        price_range = f2.slider("Rentang Harga (USD)", 50000, 3000000, (100000, 1600000), step=50000, format="$%d")
        bed_choices = sorted([int(b) for b in clean_df["Bedrooms"].dropna().unique() if 1 <= b <= 7])
        selected_beds = f3.multiselect("Jumlah Kamar Tidur", bed_choices, default=bed_choices[:4])
        only_water = f4.toggle("Tepi Air Saja", value=False)

    mask = (clean_df["SalePrice"] >= price_range[0]) & (clean_df["SalePrice"] <= price_range[1])
    if sel_tiers:
        mask &= clean_df["PropertyTier"].isin(sel_tiers)
    if selected_beds:
        mask &= clean_df["Bedrooms"].isin(selected_beds)
    if only_water:
        mask &= clean_df["IsWaterfront"] == 1

    df_filtered = clean_df[mask]
    if df_filtered.empty:
        st.warning("Tidak ada transaksi yang cocok dengan kombinasi filter saat ini. Longgarkan salah satu batas filter.")
        return

    tab_map, tab_sub = st.tabs(["Peta Sebaran Spasial", "Perbandingan Submarket (Top 10)"])

    with tab_map:
        st.subheader("Peta Spasial Properti King County")
        sample_n = min(1200, len(df_filtered))
        st.caption(
            f"Menampilkan sampel {sample_n:,} titik dari {len(df_filtered):,} transaksi hasil filter "
            f"(gaya peta menyesuaikan mode {'Gelap' if tokens['mode'] == 'dark' else 'Terang'})."
        )
        cols_needed = ["Latitude", "Longitude", "SalePrice", "SqFtTotLiving", "ZipCode", "DistrictName"]
        map_sample = df_filtered[cols_needed].dropna().sample(sample_n, random_state=42)
        st.plotly_chart(build_spatial_map(map_sample, tokens), width="stretch", theme=None)

    with tab_sub:
        st.subheader("Perbandingan Submarket Berdasarkan Volume Transaksi")
        st.caption("Top 10 kode pos dengan jumlah transaksi tertinggi pada hasil filter aktif.")
        sub = (
            df_filtered.groupby("ZipCode")
            .agg(
                Wilayah=("DistrictName", lambda s: str(s.mode().iloc[0]).title()),
                Unit=("SalePrice", "count"),
                Median_Harga=("SalePrice", "median"),
                Median_PPSF=("PricePerSqFt", "median"),
            )
            .sort_values("Unit", ascending=False)
            .head(10)
            .reset_index()
        )
        sub_disp = pd.DataFrame({
            "Kode Pos": sub["ZipCode"],
            "Distrik": sub["Wilayah"],
            "Jumlah Unit": sub["Unit"].map("{:,}".format),
            "Median Harga": sub["Median_Harga"].map(format_usd),
            "Median / sq.ft": sub["Median_PPSF"].map(format_usd),
        })
        render_semantic_table(sub_disp)
        st.download_button(
            "Unduh Ringkasan Submarket (CSV)",
            data=sub_disp.to_csv(index=False).encode("utf-8"),
            file_name="ringkasan_submarket_king_county.csv",
            mime="text/csv",
        )

    with st.expander("Statistik Deskriptif Hasil Filter", expanded=False):
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Properti Terpilih", f"{len(df_filtered):,}", border=True)
        s2.metric("Rata-rata Harga", format_usd(df_filtered["SalePrice"].mean()), border=True)
        s3.metric("Harga Terendah", format_usd(df_filtered["SalePrice"].min()), border=True)
        s4.metric("Harga Tertinggi", format_usd(df_filtered["SalePrice"].max()), border=True)

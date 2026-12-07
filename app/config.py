"""Konfigurasi, pemuatan model ter-cache, dan kontribusi fitur lokal KingCounty-AVM."""

import json
import os
import joblib
import numpy as np
import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
DATA_DIR = os.path.join(BASE_DIR, "data", "processed")

TIER_DISPLAY_MAP = {
    "Entry-Level": "Terjangkau",
    "Mid-Market": "Menengah",
    "Luxury": "Mewah",
}
TIER_RAW_MAP = {v: k for k, v in TIER_DISPLAY_MAP.items()}


def localize_tier(raw_tier: str) -> str:
    """Memetakan label segmen dataset mentah ke label antarmuka berbahasa Indonesia."""
    return TIER_DISPLAY_MAP.get(str(raw_tier), str(raw_tier))


@st.cache_resource
def load_models_and_metadata():
    """Memuat model regresi, classifier tier, dan metadata dengan fallback aman."""
    reg_path = os.path.join(MODELS_DIR, "best_valuation_model.joblib")
    clf_path = os.path.join(MODELS_DIR, "market_tier_classifier.joblib")
    meta_path = os.path.join(MODELS_DIR, "model_metadata.json")

    with open(meta_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    try:
        reg_model = joblib.load(reg_path)
        clf_model = joblib.load(clf_path)
        smoke = pd.DataFrame([metadata["feature_defaults"]])[metadata["features"]]
        reg_model.predict(smoke)
        clf_model.predict(smoke)
    except Exception:
        from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

        df_train = pd.read_csv(
            os.path.join(DATA_DIR, "king_county_clean.csv"),
            dtype={"ZipCode": str},
            low_memory=False,
        )
        X = df_train[metadata["features"]]
        reg_model = HistGradientBoostingRegressor(max_iter=250, learning_rate=0.08, random_state=42).fit(
            X, np.log(df_train["SalePrice"])
        )
        clf_model = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.08, random_state=42).fit(
            X, df_train["PropertyTier"]
        )
    return reg_model, clf_model, metadata


@st.cache_resource
def load_kmeans_data():
    """Memuat artefak K-Means micro-market clustering."""
    kmeans_path = os.path.join(MODELS_DIR, "kmeans_cluster_model.joblib")
    if os.path.exists(kmeans_path):
        try:
            return joblib.load(kmeans_path)
        except Exception:
            return None
    return None


def assign_kmeans_cluster(kmeans_data, lat, lon, price):
    """Menentukan klaster mikro-pasar spasial dengan skema kunci cluster_id/archetype."""
    if not kmeans_data or "model" not in kmeans_data or "scaler" not in kmeans_data:
        return 0, "Klaster Geospasial Standar"
    try:
        scaler, model = kmeans_data["scaler"], kmeans_data["model"]
        log_price = float(np.log(max(10000.0, float(price))))
        df_feat = pd.DataFrame([[lat, lon, log_price]], columns=["Latitude", "Longitude", "LogPrice"])
        cluster_id = int(model.predict(scaler.transform(df_feat))[0])
        profiles = kmeans_data.get("cluster_profiles", [])
        profile = next(
            (p for p in profiles if p.get("cluster_id") == cluster_id or p.get("Cluster") == cluster_id),
            None,
        )
        archetype = (
            profile.get("archetype") or profile.get("Profil_Mikro_Pasar")
            if profile
            else f"Klaster {cluster_id}"
        )
        return cluster_id, str(archetype)
    except Exception:
        return 0, "Klaster Geospasial Standar"


@st.cache_data
def load_clean_data_sample():
    """Memuat dataset analitik bersih King County dengan ZipCode 5 digit bertipe string."""
    clean_csv_path = os.path.join(DATA_DIR, "king_county_clean.csv")
    df = pd.read_csv(clean_csv_path, dtype={"ZipCode": str}, low_memory=False)
    df["ZipCode"] = df["ZipCode"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    return df


def get_zip_coordinates(df):
    """Mengekstrak koordinat median Lat/Lon per ZipCode 5-digit yang valid."""
    valid_df = df[df["ZipCode"].str.match(r"^\d{5}$", na=False)]
    coords = valid_df.groupby("ZipCode")[["Latitude", "Longitude"]].median().to_dict(orient="index")
    return coords, sorted(coords.keys())


def compute_local_feature_contributions(reg_model, input_df, metadata):
    """Menghitung sensitivitas fitur lokal lewat penggantian ke baseline median."""
    defaults = metadata["feature_defaults"]
    features = metadata["features"]
    base_pred = float(np.exp(reg_model.predict(input_df[features])[0]))

    groups = [
        ("Lokasi Spasial (Lat/Lon)", ["Latitude", "Longitude"]),
        ("Luas Bangunan (SqFt Living)", ["SqFtTotLiving"]),
        ("Kualitas Konstruksi (Grade)", ["BldgGrade"]),
        ("Luas Tanah (SqFt Lot)", ["SqFtLot"]),
        ("Kondisi & Usia Properti", ["Condition", "PropertyAge", "IsRenovated"]),
        ("Kamar Tidur & Mandi", ["Bedrooms", "TotalBaths", "Stories"]),
        ("Pemandangan & Tepi Air", ["HasView", "IsWaterfront"]),
    ]

    rows = []
    for label, cols in groups:
        cf = input_df[features].copy()
        for c in cols:
            if c in defaults:
                cf[c] = defaults[c]
        cf_pred = float(np.exp(reg_model.predict(cf)[0]))
        rows.append({"Kelompok Fitur": label, "Dampak Marginal ($)": base_pred - cf_pred})

    rows.sort(key=lambda r: abs(r["Dampak Marginal ($)"]), reverse=True)
    return rows

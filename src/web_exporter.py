"""
Modul Eksportir Payload Web Vercel (Single Source of Truth): KingCounty-AVM
Mengompilasi statistik empiris dataset & model_metadata.json ke web/data/dashboard_payload.json
agar angka pada Vercel SPA 100% sinkron dengan pipeline Python.
"""

import json
import os
import numpy as np
import pandas as pd


ZIP_DISPLAY_NAMES = {
    "98004": "Bellevue Downtown / Medina Border",
    "98039": "Medina Waterfront Exclusive",
    "98040": "Mercer Island Estates",
    "98033": "Kirkland Waterfront District",
    "98052": "Redmond Tech Corridor",
    "98112": "Seattle Capitol Hill / Madison Park",
    "98105": "Seattle Laurelhurst / U-District",
    "98115": "Seattle Green Lake / Wedgwood",
    "98117": "Seattle Ballard / Crown Hill",
    "98119": "Seattle Queen Anne West",
    "98101": "Seattle Downtown / Belltown",
    "98027": "Issaquah Highlands / Valley",
    "98029": "Sammamish Plateau",
    "98011": "Bothell North / Sammamish River",
    "98055": "Renton Highlands & South Core",
    "98031": "Kent East Hill Submarket",
    "98001": "Auburn Valley & Lake Tapps",
    "98023": "Federal Way & Puget Sound",
    "98022": "Enumclaw & Foothills Rural",
}

CLUSTER_COLORS = ["#006948", "#0D9488", "#0284C7", "#7C3AED", "#059669", "#D97706"]


def export_web_payload(df_clustered, metadata, output_path):
    """Menulis payload JSON terverifikasi untuk konsumsi statis Vercel web SPA."""
    best_name = metadata["model_name"]
    best_reg = metadata["metrics_regression"][best_name]
    iaao = metadata.get("iaao_metrics", {})
    cv = metadata.get("cross_validation", {})

    tier_counts = df_clustered["PropertyTier"].value_counts(normalize=True).to_dict()
    zip_stats = {}
    for z, grp in df_clustered.groupby("ZipCode"):
        z_str = str(z)
        if len(grp) < 15 and z_str not in ZIP_DISPLAY_NAMES:
            continue
        med_p = float(grp["SalePrice"].median())
        ppsf = float((grp["SalePrice"] / np.maximum(1, grp["SqFtTotLiving"])).median())
        dom_cluster = int(grp["Cluster"].mode().iloc[0]) if "Cluster" in grp.columns else 0
        tier = "entry" if med_p < 350000 else ("mid" if med_p <= 700000 else "luxury")
        district = str(grp["DistrictName"].mode().iloc[0]).title() if "DistrictName" in grp.columns else "King County"
        zip_stats[z_str] = {
            "name": ZIP_DISPLAY_NAMES.get(z_str, f"{district} ({z_str})"),
            "tier": tier,
            "medianPrice": round(med_p),
            "ppsqft": round(ppsf),
            "lat": round(float(grp["Latitude"].median()), 5),
            "lon": round(float(grp["Longitude"].median()), 5),
            "cluster": dom_cluster,
            "count": int(len(grp)),
        }

    clusters = []
    for idx, cp in enumerate(metadata["unsupervised_learning"]["cluster_profiles"]):
        clusters.append({
            "id": int(cp["cluster_id"]),
            "name": cp["archetype"],
            "medianPrice": round(float(cp["median_price"])),
            "meanPrice": round(float(cp["mean_price"])),
            "units": int(cp["property_count"]),
            "sharePct": float(cp["market_share_pct"]),
            "medianSqft": round(float(cp["median_sqft_living"])),
            "medianGrade": float(cp["median_grade"]),
            "lat": float(cp["centroid_lat"]),
            "lon": float(cp["centroid_lon"]),
            "color": CLUSTER_COLORS[idx % len(CLUSTER_COLORS)],
        })

    # Ambil sampel pembanding empiris representatif per klaster dari dataset riil
    comps = []
    for cid in sorted(df_clustered["Cluster"].unique()):
        sub = df_clustered[df_clustered["Cluster"] == cid]
        med = sub["SalePrice"].median()
        nearest = sub.iloc[(sub["SalePrice"] - med).abs().argsort()[:3]]
        for idx_r, row in nearest.iterrows():
            comps.append({
                "id": f"KC-{int(idx_r):05d}",
                "district": str(row.get("DistrictName", "KING COUNTY")).title(),
                "zip": str(row["ZipCode"]),
                "beds": int(row["Bedrooms"]),
                "baths": float(row["TotalBaths"]),
                "sqft": int(row["SqFtTotLiving"]),
                "grade": int(row["BldgGrade"]),
                "price": round(float(row["SalePrice"])),
                "lat": round(float(row["Latitude"]), 5),
                "lon": round(float(row["Longitude"]), 5),
                "cluster": int(cid),
            })

    payload = {
        "summary": {
            "totalUnits": int(len(df_clustered)),
            "trainSamples": int(metadata["train_samples"]),
            "testSamples": int(metadata["test_samples"]),
            "medianPrice": round(float(df_clustered["SalePrice"].median())),
            "avgPricePerSqFt": round(float(df_clustered["PricePerSqFt"].median())),
            "coverage": "King County, Washington",
            "modelName": best_name,
            "clfModelName": metadata["metrics_classification"]["best_model"],
            "clfAccuracy": float(metadata["metrics_classification"]["accuracy"]),
            "clfMacroF1": float(metadata["metrics_classification"]["macro_f1"]),
            "rSquared": float(best_reg["R2_log"]),
            "rmseLog": float(best_reg["RMSE_log"]),
            "testMAPE": float(best_reg["MAPE"]),
            "maeDollars": round(float(best_reg["MAE_dollars"])),
            "cod": float(iaao.get("cod_pct", 0.0)),
            "prd": float(iaao.get("prd", 1.0)),
            "prb": float(iaao.get("prb", 0.0)),
            "medianRatio": float(iaao.get("median_ratio", 1.0)),
            "within10Pct": float(iaao.get("within_10pct", 0.0)),
            "within15Pct": float(iaao.get("within_15pct", 0.0)),
            "p10Multiplier": float(iaao.get("p10_multiplier", 0.85)),
            "p90Multiplier": float(iaao.get("p90_multiplier", 1.18)),
            "cv5R2Mean": float(cv.get("stratified_5fold_r2_mean", best_reg["R2_log"])),
            "cv5R2Std": float(cv.get("stratified_5fold_r2_std", 0.0)),
            "spatialCvR2Mean": float(cv.get("spatial_group_5fold_r2_mean", 0.0)),
        },
        "marketTiers": {
            "entry": {"label": "Entry-Level (<$350k)", "pct": round(tier_counts.get("Entry-Level", 0) * 100, 1)},
            "mid": {"label": "Mid-Market ($350k-$700k)", "pct": round(tier_counts.get("Mid-Market", 0) * 100, 1)},
            "luxury": {"label": "Luxury (>$700k)", "pct": round(tier_counts.get("Luxury", 0) * 100, 1)},
        },
        "benchmarkRegression": metadata["metrics_regression"],
        "strataIAAO": metadata.get("strata_iaao", []),
        "residualDiagnostics": metadata.get("residual_diagnostics", {}),
        "clusteringMetrics": metadata["unsupervised_learning"]["metrics"],
        "featureImportance": metadata["feature_importance_ranked"][:10],
        "zipcodes": zip_stats,
        "clusters": clusters,
        "comparables": comps,
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload

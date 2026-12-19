"""
Modul Unsupervised Learning: K-Means Micro-Market Clustering (k=6)
dan pencarian properti pembanding empiris (Empirical Comps).
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score
from src.plots import save_cluster_figure


def assign_cluster_archetype(row):
    """Menetapkan label deskriptif mikro-pasar berdasar harga median dan koordinat."""
    med, lon, lat = row['Median_Harga'], row['Rata_Longitude'], row['Rata_Latitude']
    if med < 290000:
        return "Southwest Corridor (Affordable Urban / Tukwila-Burien)"
    if med < 350000:
        return "Southeast Valley Suburban (Kent-Auburn-Renton)"
    if med < 450000 and lon > -122.0:
        return "East Foothills & Rural Acreage (Snoqualmie-Enumclaw)"
    if med < 500000 and lat > 47.63:
        return "North Seattle Metro Urban Core (City Core-Shoreline)"
    if med < 750000:
        return "Eastside Suburban Tech Corridor (Redmond-Sammamish-Kirkland)"
    return "West Bellevue & Lakefront Luxury Prestige (Medina-Mercer Island)"


def train_kmeans_clustering(df, n_clusters=6, random_state=42, models_dir=None, figures_dir=None):
    """Melatih K-Means berbasis Latitude, Longitude, dan ln(SalePrice)."""
    base_dir = os.path.dirname(os.path.dirname(__file__))
    models_dir = models_dir or os.path.join(base_dir, "models")
    os.makedirs(models_dir, exist_ok=True)
    if figures_dir:
        os.makedirs(figures_dir, exist_ok=True)

    X_cluster = df[['Latitude', 'Longitude']].copy()
    X_cluster['LogPrice'] = np.log(df['SalePrice'])
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_cluster)

    kmeans = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    labels = kmeans.fit_predict(X_scaled)
    df_clustered = df.copy()
    df_clustered['Cluster'] = labels

    sample_idx = np.random.RandomState(random_state).choice(len(df), size=min(5000, len(df)), replace=False)
    metrics = {
        'inertia': float(kmeans.inertia_),
        'silhouette': float(silhouette_score(X_scaled[sample_idx], labels[sample_idx])),
        'calinski_harabasz': float(calinski_harabasz_score(X_scaled, labels)),
        'davies_bouldin': float(davies_bouldin_score(X_scaled, labels)),
    }

    summary = df_clustered.groupby('Cluster').agg(
        Jumlah_Properti=('SalePrice', 'count'),
        Persentase_Pasar=('SalePrice', lambda x: len(x) / len(df) * 100),
        Median_Harga=('SalePrice', 'median'),
        Mean_Harga=('SalePrice', 'mean'),
        Median_SqFtLiving=('SqFtTotLiving', 'median'),
        Median_BldgGrade=('BldgGrade', 'median'),
        Rata_Latitude=('Latitude', 'mean'),
        Rata_Longitude=('Longitude', 'mean'),
    ).reset_index()
    summary['Profil_Mikro_Pasar'] = summary.apply(assign_cluster_archetype, axis=1)
    summary = summary.sort_values(by='Median_Harga').reset_index(drop=True)

    profiles = [
        {
            'cluster_id': int(r['Cluster']),
            'archetype': str(r['Profil_Mikro_Pasar']),
            'property_count': int(r['Jumlah_Properti']),
            'market_share_pct': round(float(r['Persentase_Pasar']), 2),
            'median_price': float(r['Median_Harga']),
            'mean_price': float(r['Mean_Harga']),
            'median_sqft_living': float(r['Median_SqFtLiving']),
            'median_grade': float(r['Median_BldgGrade']),
            'centroid_lat': round(float(r['Rata_Latitude']), 5),
            'centroid_lon': round(float(r['Rata_Longitude']), 5),
        }
        for _, r in summary.iterrows()
    ]

    save_cluster_figure(df_clustered, scaler.inverse_transform(kmeans.cluster_centers_), n_clusters)
    bundle = {
        'model': kmeans, 'scaler': scaler, 'features': ['Latitude', 'Longitude', 'LogPrice'],
        'n_clusters': n_clusters, 'cluster_profiles': profiles, 'metrics': metrics,
    }
    joblib.dump(bundle, os.path.join(models_dir, "kmeans_cluster_model.joblib"))
    return bundle, df_clustered


def find_cluster_comparables(df, target_lat, target_lon, target_price, kmeans_bundle=None, n_comps=5):
    """Menemukan properti pembanding empiris terdekat di klaster mikro-pasar yang sama."""
    if kmeans_bundle is None:
        base_dir = os.path.dirname(os.path.dirname(__file__))
        kmeans_bundle = joblib.load(os.path.join(base_dir, "models", "kmeans_cluster_model.joblib"))

    scaler, kmeans = kmeans_bundle['scaler'], kmeans_bundle['model']
    target_df = pd.DataFrame([[target_lat, target_lon, np.log(max(10000.0, float(target_price)))]],
                             columns=['Latitude', 'Longitude', 'LogPrice'])
    target_scaled = scaler.transform(target_df)
    target_cluster = int(kmeans.predict(target_scaled)[0])

    work_df = df.copy()
    if 'Cluster' not in work_df.columns:
        pool_all = work_df[['Latitude', 'Longitude']].copy()
        pool_all['LogPrice'] = np.log(work_df['SalePrice'])
        work_df['Cluster'] = kmeans.predict(scaler.transform(pool_all))

    cluster_pool = work_df[work_df['Cluster'] == target_cluster].copy()
    if cluster_pool.empty:
        cluster_pool = work_df.copy()

    pool_vecs = cluster_pool[['Latitude', 'Longitude']].copy()
    pool_vecs['LogPrice'] = np.log(cluster_pool['SalePrice'])
    dists = np.linalg.norm(scaler.transform(pool_vecs) - target_scaled, axis=1)
    cluster_pool['DistanceScore'] = dists
    cluster_pool['MatchScore'] = np.clip(100 * np.exp(-0.35 * dists), 50.0, 99.9).round(1)
    return target_cluster, cluster_pool.sort_values(by='DistanceScore').head(n_comps)

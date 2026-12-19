"""
Modul Visualisasi Evaluasi Model & Klaster: KingCounty-AVM
Menghasilkan 5 grafik diagnostik publikasi ke reports/figures/.
"""

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix
from src.utils import save_fig


def save_cluster_figure(df_clustered, centers_orig, n_clusters):
    """Menyimpan visualisasi spasial & boxplot harga per klaster mikro-pasar."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))
    palette = sns.color_palette("tab10", n_colors=n_clusters)
    sns.scatterplot(
        data=df_clustered, x='Longitude', y='Latitude', hue='Cluster',
        palette=palette, alpha=0.35, s=15, ax=axes[0], legend='full'
    )
    axes[0].scatter(
        centers_orig[:, 1], centers_orig[:, 0], c='red', marker='*',
        s=250, edgecolors='black', linewidth=1.5, label='Centroid Klaster'
    )
    axes[0].set_title("Peta Sebaran 6 Klaster Mikro-Pasar Properti King County", fontsize=12, fontweight='bold')
    axes[0].set_xlabel("Longitude (WGS84)", fontsize=11)
    axes[0].set_ylabel("Latitude (WGS84)", fontsize=11)
    axes[0].legend(title="Cluster ID", loc="lower left", fontsize=9)

    sns.boxplot(
        data=df_clustered, x='Cluster', y=df_clustered['SalePrice'] / 1000,
        hue='Cluster', palette=palette, legend=False, ax=axes[1], showfliers=False
    )
    axes[1].set_title("Distribusi Harga Properti per Klaster Mikro-Pasar ($1,000 USD)", fontsize=12, fontweight='bold')
    axes[1].set_xlabel("Cluster ID", fontsize=11)
    axes[1].set_ylabel("Harga Jual ($1,000)", fontsize=11)
    plt.tight_layout()
    save_fig("micro_market_clusters")
    plt.close()


def generate_evaluation_plots(y_test, ylog_test, best_reg_model, best_reg_name,
                              X_test, sorted_features, ytier_test, tier_preds):
    """Menyimpan 4 grafik evaluasi utama: actual vs pred, residual, importance, CM."""
    style = 'seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default'
    plt.style.use(style)
    pred_log = best_reg_model.predict(X_test)
    pred_dollars = np.exp(pred_log)

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(y_test / 1000, pred_dollars / 1000, alpha=0.25, color="#1f77b4", s=20)
    max_val = max(y_test.max(), pred_dollars.max()) / 1000
    ax.plot([0, max_val], [0, max_val], 'r--', lw=2, label="Garis Ideal (y = x)")
    ax.set_title("Evaluasi Nilai Aktual vs Prediksi Model AVM (Ribuan USD)", fontsize=13, fontweight='bold')
    ax.set_xlabel("Harga Aktual Transaksi ($1,000)", fontsize=11)
    ax.set_ylabel("Harga Prediksi Model ($1,000)", fontsize=11)
    ax.legend()
    save_fig("actual_vs_predicted")
    plt.close()

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(ylog_test - pred_log, kde=True, color="#2ca02c", ax=ax, bins=50)
    ax.set_title(f"Distribusi Residual Logaritma ({best_reg_name})", fontsize=13, fontweight='bold')
    ax.set_xlabel("Residual (Log Actual - Log Pred)", fontsize=11)
    ax.set_ylabel("Frekuensi", fontsize=11)
    save_fig("residuals_distribution")
    plt.close()

    top_10 = sorted_features[:10]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh([x[0] for x in top_10][::-1], [x[1] for x in top_10][::-1], color="#3366cc")
    ax.set_title("10 Fitur Paling Berpengaruh (Permutation Importance)", fontsize=13, fontweight='bold')
    ax.set_xlabel("Penurunan R2 saat Fitur Diacak", fontsize=11)
    save_fig("feature_importance")
    plt.close()

    cm = confusion_matrix(ytier_test, tier_preds, labels=['Entry-Level', 'Mid-Market', 'Luxury'])
    fig, ax = plt.subplots(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=['Entry', 'Mid', 'Luxury'],
                yticklabels=['Entry', 'Mid', 'Luxury'], ax=ax)
    ax.set_title("Confusion Matrix Klasifikasi Tier Properti", fontsize=13, fontweight='bold')
    ax.set_xlabel("Prediksi Model", fontsize=11)
    ax.set_ylabel("Kelas Aktual", fontsize=11)
    save_fig("confusion_matrix_tiers")
    plt.close()

"""Builder grafik Plotly & peta spasial yang 100% mengikuti token tema aktif."""

from __future__ import annotations

from typing import Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from theme.tokens import apply_plotly_theme, format_usd


def build_contribution_chart(contribs: list[dict[str, Any]], tokens: dict[str, str]) -> go.Figure:
    """Grafik batang horizontal diverging untuk kontribusi marginal kelompok fitur."""
    df = pd.DataFrame(contribs).iloc[::-1]
    vals = df["Dampak Marginal ($)"].tolist()
    short_y = [str(lbl).split(" (")[0] for lbl in df["Kelompok Fitur"]]
    colors = [tokens["chart_pos"] if v >= 0 else tokens["chart_neg"] for v in vals]
    labels = [format_usd(v, signed=True) for v in vals]
    lo, hi = min(vals + [0.0]), max(vals + [0.0])
    span = max(abs(hi - lo), 50000.0)
    x_min = (lo - max(span * 0.62, 175000.0)) if lo < 0 else -span * 0.04
    x_max = hi + max(span * 0.42, 95000.0)

    fig = go.Figure(go.Bar(
        x=vals, y=short_y, orientation="h",
        marker_color=colors, text=labels, textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>Dampak Marginal: %{text}<extra></extra>",
    ))
    fig.update_layout(xaxis={"title": "Selisih terhadap Median Pasar (USD)", "range": [x_min, x_max]}, yaxis_title="")
    return apply_plotly_theme(fig, tokens, height=320)


def build_spatial_map(df_sample: pd.DataFrame, tokens: dict[str, str]) -> go.Figure:
    """Peta spasial scatter_map dengan basemap sinkron tema (Positron / Darkmatter)."""
    plot_df = df_sample.copy()
    plot_df["Distrik"] = plot_df["DistrictName"].astype(str).str.title()
    plot_df["HargaFormatted"] = plot_df["SalePrice"].map(format_usd)
    color_scale = "Tealgrn" if tokens["mode"] == "light" else "Emrld"

    fig = px.scatter_map(
        plot_df, lat="Latitude", lon="Longitude", color="SalePrice",
        color_continuous_scale=color_scale, hover_name="Distrik",
        hover_data={
            "ZipCode": True, "HargaFormatted": True, "SqFtTotLiving": ":,",
            "SalePrice": False, "Latitude": False, "Longitude": False,
        },
        labels={
            "ZipCode": "Kode Pos", "HargaFormatted": "Harga Jual",
            "SqFtTotLiving": "Luas Bangunan (sq.ft)", "SalePrice": "Harga (USD)",
        },
        zoom=9.2,
        center={"lat": float(plot_df["Latitude"].median()), "lon": float(plot_df["Longitude"].median())},
        map_style=tokens["map_style"],
    )
    fig.update_traces(marker={"size": 7, "opacity": 0.78})
    fig.update_layout(
        margin={"l": 0, "r": 0, "t": 8, "b": 0},
        coloraxis_colorbar={
            "title": {"text": "Harga (USD)", "font": {"color": tokens["text_secondary"]}},
            "tickfont": {"color": tokens["text_secondary"]},
            "tickprefix": "$",
        },
    )
    return apply_plotly_theme(fig, tokens, height=440)


def build_renovation_roi_chart(rows: list[dict[str, Any]], tokens: dict[str, str]) -> go.Figure:
    """Grafik batang perbandingan estimasi modal vs dampak nilai ML tiap paket renovasi."""
    df = pd.DataFrame(rows)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Estimasi Biaya Modal", y=df["Paket"], x=df["Biaya"],
        orientation="h", marker_color=tokens["chart_neutral"],
        hovertemplate="%{y}<br>Biaya: $%{x:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        name="Kenaikan Nilai (Model ML)", y=df["Paket"], x=df["Dampak"], orientation="h",
        marker_color=[tokens["chart_pos"] if v >= 0 else tokens["chart_neg"] for v in df["Dampak"]],
        hovertemplate="%{y}<br>Dampak Nilai: $%{x:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        barmode="group", xaxis_title="Nominal (USD)", yaxis_title="",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "left", "x": 0},
    )
    return apply_plotly_theme(fig, tokens, height=320)


def build_model_comparison_chart(metrics_reg: dict[str, dict[str, float]], best_name: str, tokens: dict[str, str]) -> go.Figure:
    """Grafik batang horizontal perbandingan R2 (Log) seluruh model regresi."""
    items = sorted(metrics_reg.items(), key=lambda kv: kv[1]["R2_log"])
    names, scores = [k for k, _ in items], [v["R2_log"] for _, v in items]
    colors = [tokens["accent"] if k == best_name else tokens["chart_neutral"] for k in names]

    fig = go.Figure(go.Bar(
        x=scores, y=names, orientation="h", marker_color=colors,
        text=[f"{s:.4f}" for s in scores], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>Holdout R2 (Log): %{x:.4f}<extra></extra>",
    ))
    fig.update_layout(xaxis={"title": "Holdout R2 (Skala Logaritmik)", "range": [0, 1.08]}, yaxis_title="")
    return apply_plotly_theme(fig, tokens, height=310)


def build_importance_chart(fi_ranked: list[list[Any]], tokens: dict[str, str]) -> go.Figure:
    """Grafik batang horizontal Top 10 Permutation Importance (Delta R2)."""
    top = list(reversed(fi_ranked[:10]))
    names, vals = [str(item[0]) for item in top], [float(item[1]) for item in top]
    max_v = max(vals + [0.1])

    fig = go.Figure(go.Bar(
        x=vals, y=names, orientation="h", marker_color=tokens["accent"],
        text=[f"{v:.4f}" for v in vals], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>Penurunan R2: %{x:.5f}<extra></extra>",
    ))
    fig.update_layout(xaxis={"title": "Penurunan R2 (5 Pengulangan)", "range": [0, max_v * 1.24]}, yaxis_title="")
    return apply_plotly_theme(fig, tokens, height=360)

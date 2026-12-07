"""Token warna semantik Terang/Gelap (WCAG 2.1 AA/AAA + APCA) dan utilitas format."""

from __future__ import annotations

from typing import Any

LIGHT_TOKENS: dict[str, str] = {
    "mode": "light",
    "bg_canvas": "#F6F8FB",
    "bg_surface": "#FFFFFF",
    "bg_sidebar": "#FFFFFF",
    "bg_muted": "#EDF2F7",
    "bg_input": "#FFFFFF",
    "text_primary": "#0F172A",
    "text_secondary": "#475569",
    "accent": "#006948",
    "accent_solid": "#006948",
    "on_accent": "#FFFFFF",
    "border_subtle": "#CBD5E1",
    "border_control": "#75849A",
    "focus_ring": "#006948",
    "pass_fg": "#065F46",
    "pass_bg": "#ECFDF5",
    "warn_fg": "#92400E",
    "warn_bg": "#FFFBEB",
    "fail_fg": "#991B1B",
    "fail_bg": "#FEF2F2",
    "info_fg": "#075985",
    "info_bg": "#F0F9FF",
    "chart_pos": "#059669",
    "chart_neg": "#DC2626",
    "chart_neutral": "#475569",
    "chart_grid": "#DCE3EC",
    "map_style": "carto-positron",
}

DARK_TOKENS: dict[str, str] = {
    "mode": "dark",
    "bg_canvas": "#0D131C",
    "bg_surface": "#151E2C",
    "bg_sidebar": "#111824",
    "bg_muted": "#1C283A",
    "bg_input": "#1A2434",
    "text_primary": "#EDF2F7",
    "text_secondary": "#C7D3E1",
    "accent": "#4ADEAA",
    "accent_solid": "#047857",
    "on_accent": "#FFFFFF",
    "border_subtle": "#465A75",
    "border_control": "#647894",
    "focus_ring": "#4ADEAA",
    "pass_fg": "#6EE7B7",
    "pass_bg": "#0D2B22",
    "warn_fg": "#FCD34D",
    "warn_bg": "#2D2109",
    "fail_fg": "#FECACA",
    "fail_bg": "#311419",
    "info_fg": "#BAE6FD",
    "info_bg": "#0F2436",
    "chart_pos": "#34D399",
    "chart_neg": "#F87171",
    "chart_neutral": "#94A3B8",
    "chart_grid": "#2A394E",
    "map_style": "carto-darkmatter",
}


def get_tokens(mode: str) -> dict[str, str]:
    """Mengembalikan kamus token warna sesuai mode ('light' atau 'dark')."""
    return DARK_TOKENS if str(mode).lower() == "dark" else LIGHT_TOKENS


def format_usd(amount: float, signed: bool = False) -> str:
    """Memformat nominal USD dengan tanda minus di depan simbol dolar (-$11,175)."""
    val = float(amount)
    abs_txt = f"${abs(val):,.0f}"
    if val < 0:
        return f"-{abs_txt}"
    if signed and val > 0:
        return f"+{abs_txt}"
    return abs_txt


def build_css_vars(tokens: dict[str, str]) -> str:
    """Membangun blok deklarasi CSS custom properties (--kc-*) dari kamus token."""
    lines = [":root {"]
    for key, val in tokens.items():
        if key in ("mode", "map_style"):
            continue
        css_key = key.replace("_", "-")
        lines.append(f"  --kc-{css_key}: {val};")
    lines.append(f"  color-scheme: {tokens['mode']};")
    lines.append("}")
    return "\n".join(lines)


def apply_plotly_theme(fig: Any, tokens: dict[str, str], height: int = 340) -> Any:
    """Menyelaraskan layout, tipografi, grid, margin, dan hoverlabel Plotly ke token tema."""
    fig.update_layout(
        height=height,
        margin={"l": 16, "r": 76, "t": 28, "b": 52},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
            "color": tokens["text_primary"],
            "size": 12,
        },
        hoverlabel={
            "bgcolor": tokens["bg_surface"],
            "bordercolor": tokens["border_control"],
            "font": {"color": tokens["text_primary"], "size": 12},
        },
        legend={
            "font": {"color": tokens["text_secondary"], "size": 12},
            "bgcolor": "rgba(0,0,0,0)",
        },
    )
    fig.update_xaxes(
        automargin=True,
        title_standoff=14,
        gridcolor=tokens["chart_grid"],
        zerolinecolor=tokens["border_control"],
        tickfont={"color": tokens["text_secondary"], "size": 11},
        title_font={"color": tokens["text_secondary"], "size": 12},
    )
    fig.update_yaxes(
        automargin=True,
        gridcolor=tokens["chart_grid"],
        zerolinecolor=tokens["border_control"],
        tickfont={"color": tokens["text_secondary"], "size": 11},
        title_font={"color": tokens["text_secondary"], "size": 12},
    )
    return fig

"""Kontroler toggle tema Terang/Gelap dan penyuntik CSS token via API resmi st.html()."""

from __future__ import annotations

import html
from pathlib import Path
import pandas as pd
import streamlit as st

from .tokens import build_css_vars, get_tokens

THEME_DIR = Path(__file__).resolve().parent
CSS_FILES = (THEME_DIR / "base.css", THEME_DIR / "widgets.css")


def _detect_initial_dark() -> bool:
    """Mendeteksi apakah konteks browser/Streamlit awal menggunakan tema gelap."""
    try:
        ctx_theme = getattr(getattr(st, "context", None), "theme", None)
        return getattr(ctx_theme, "type", None) == "dark"
    except Exception:
        return False


def render_theme_toggle() -> str:
    """Merender switch toggle tema Terang/Gelap di sidebar dan mengembalikan mode aktif."""
    if "kc_dark_mode" not in st.session_state:
        st.session_state["kc_dark_mode"] = _detect_initial_dark()

    is_dark = st.toggle(
        "Mode Gelap",
        key="kc_dark_mode",
        help="Aktifkan untuk beralih ke tema gelap; matikan untuk tema terang.",
    )
    mode = "dark" if is_dark else "light"
    st.session_state["kc_theme_mode"] = mode
    st.caption(f"Tema aktif: {'Gelap' if is_dark else 'Terang'}")
    return mode


def inject_theme_css(mode: str) -> dict[str, str]:
    """Menyuntikkan variabel CSS dan stylesheet tema aktif melalui API resmi st.html()."""
    tokens = get_tokens(mode)
    css_parts = [build_css_vars(tokens)] + [p.read_text(encoding="utf-8") for p in CSS_FILES]
    st.html("<style>\n" + "\n".join(css_parts) + "\n</style>")
    return tokens


def render_semantic_table(df: pd.DataFrame) -> None:
    """Merender tabel Markdown semantik (<thead>/<th>/<td>) tanpa kolom indeks."""
    if df.empty:
        return
    cols = [str(c).replace("|", "\\|") for c in df.columns]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    body = [
        "| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in row) + " |"
        for row in df.itertuples(index=False, name=None)
    ]
    st.markdown("\n".join([header, sep, *body]))


def render_badge(label: str, tone: str = "pass") -> None:
    """Merender lencana status kontras tinggi (WCAG AA/AAA) via API resmi st.html()."""
    safe_tone = tone if tone in ("pass", "warn", "fail", "info") else "info"
    st.html(f'<span class="kc-badge kc-badge-{safe_tone}">{html.escape(str(label))}</span>')

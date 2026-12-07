"""Static audit, kontras WCAG, modular LOC, dan headless Streamlit AppTest untuk app/."""

import re
import sys
import unittest
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))


def _wcag_contrast(fg_hex: str, bg_hex: str) -> float:
    def _lum(h: str) -> float:
        h = h.lstrip("#")
        rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    l1, l2 = _lum(fg_hex), _lum(bg_hex)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


class TestStreamlitDashboard(unittest.TestCase):
    def test_static_hygiene_and_modular_loc_limits(self):
        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        self.assertFalse((ROOT / "app/.streamlit/config.toml").exists())
        app_entry_loc = len((ROOT / "app/app.py").read_text(encoding="utf-8").splitlines())
        self.assertLess(app_entry_loc, 80, f"app/app.py exceeds 80 LOC ({app_entry_loc})")

        for fpath in list((ROOT / "app").rglob("*.py")) + list((ROOT / "app").rglob("*.css")):
            txt = fpath.read_text(encoding="utf-8")
            loc = len(txt.splitlines())
            self.assertLessEqual(loc, 150, f"{fpath} exceeds 150 LOC ({loc})")
            self.assertEqual(len(emoji_re.findall(txt)), 0, f"Emoji found in {fpath}")
            self.assertNotIn("unsafe_allow_html", txt, f"unsafe_allow_html in {fpath}")
            self.assertNotIn("use_container_width", txt, f"Deprecated use_container_width in {fpath}")

    def test_currency_formatter_and_wcag_contrast_pairs(self):
        from theme import DARK_TOKENS, LIGHT_TOKENS, format_usd

        self.assertEqual(format_usd(-11175, signed=True), "-$11,175")
        self.assertEqual(format_usd(25000, signed=True), "+$25,000")
        self.assertEqual(format_usd(0, signed=True), "$0")

        for name, tok in (("light", LIGHT_TOKENS), ("dark", DARK_TOKENS)):
            self.assertGreaterEqual(_wcag_contrast(tok["text_primary"], tok["bg_canvas"]), 7.0, name)
            self.assertGreaterEqual(_wcag_contrast(tok["text_primary"], tok["bg_surface"]), 7.0, name)
            self.assertGreaterEqual(_wcag_contrast(tok["text_secondary"], tok["bg_surface"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["accent"], tok["bg_surface"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["on_accent"], tok["accent_solid"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["pass_fg"], tok["pass_bg"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["warn_fg"], tok["warn_bg"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["fail_fg"], tok["fail_bg"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["info_fg"], tok["info_bg"]), 4.5, name)
            self.assertGreaterEqual(_wcag_contrast(tok["border_control"], tok["bg_surface"]), 3.0, name)
            self.assertGreaterEqual(_wcag_contrast(tok["focus_ring"], tok["bg_surface"]), 3.0, name)

    def test_kmeans_cluster_lookup_returns_real_archetype(self):
        from config import assign_kmeans_cluster, load_kmeans_data

        km = load_kmeans_data()
        cid, name = assign_kmeans_cluster(km, 47.6194, -122.2039, 1250000)
        self.assertIsInstance(cid, int)
        self.assertNotEqual(name, f"Klaster {cid}")
        self.assertNotEqual(name, "Klaster Geospasial Standar")

    def test_headless_apptest_all_pages_light_and_dark(self):
        from streamlit.testing.v1 import AppTest

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            at = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=30)
            at.run()
            self.assertEqual(len(at.exception), 0, f"Initial exception: {at.exception}")

            for is_dark, expected_mode in ((False, "light"), (True, "dark")):
                at.sidebar.toggle[0].set_value(is_dark).run()
                self.assertEqual(len(at.exception), 0, f"Theme toggle error ({expected_mode}): {at.exception}")
                self.assertEqual(at.session_state["kc_theme_mode"], expected_mode)
                for opt in at.sidebar.radio[0].options:
                    at.sidebar.radio[0].set_value(opt).run()
                    self.assertEqual(len(at.exception), 0, f"Exception on {opt} [{expected_mode}]: {at.exception}")

            dep = [str(w.message) for w in caught if "use_container_width" in str(w.message)]
            self.assertEqual(len(dep), 0, f"Deprecation warnings: {dep}")


if __name__ == "__main__":
    unittest.main()

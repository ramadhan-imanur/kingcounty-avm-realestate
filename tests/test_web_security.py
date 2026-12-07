"""Audit keamanan, struktur SPA Vercel, bebas duplikasi HTML, dan konsistensi metrik web/."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestVercelWebDashboard(unittest.TestCase):
    def test_vercel_security_headers_and_rewrites(self):
        cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["outputDirectory"], "web")
        rewrite_srcs = {r["source"] for r in cfg.get("rewrites", [])}
        for route in ("/kalkulator", "/jelajah-pasar", "/renovasi", "/audit-model"):
            self.assertIn(route, rewrite_srcs)

        all_headers = {}
        for block in cfg.get("headers", []):
            for h in block.get("headers", []):
                all_headers[h["key"]] = h["value"]
        for required in (
            "X-Content-Type-Options",
            "X-Frame-Options",
            "Referrer-Policy",
            "Permissions-Policy",
            "Content-Security-Policy",
        ):
            self.assertIn(required, all_headers, f"Missing header: {required}")

    def test_no_duplicated_html_or_debug_screenshots_in_web(self):
        web = ROOT / "web"
        for legacy in ("kalkulator.html", "jelajah-pasar.html", "renovasi.html", "audit-model.html"):
            self.assertFalse((web / legacy).exists(), f"Legacy file still in web/: {legacy}")
        self.assertEqual(list(web.glob("screenshot_*.png")), [])
        self.assertFalse((web / "design").exists())

        # Pastikan .vercelignore tidak membuang web/data/ dan web/vercel.json sinkron
        vignore = (ROOT / ".vercelignore").read_text(encoding="utf-8")
        self.assertNotIn("\ndata/\n", "\n" + vignore + "\n", ".vercelignore must use /data/, not data/")
        web_vcfg = json.loads((web / "vercel.json").read_text(encoding="utf-8"))
        self.assertIn("/audit-model", {r["source"] for r in web_vcfg.get("rewrites", [])})

    def test_no_innerhtml_and_no_stale_fabricated_metrics(self):
        for js in list((ROOT / "web/src").rglob("*.js")) + [ROOT / "web/dist/app.bundle.js"]:
            self.assertTrue(js.exists(), f"Missing JS artifact: {js}")
            txt = js.read_text(encoding="utf-8")
            self.assertNotIn("innerHTML", txt, f"DOM XSS sink innerHTML in {js}")

        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        for stale in ("22.847", "7.14%", "11.4%", "TreeSHAP", "LightGBM", "js/data.js", "js/app.js", 'type="module"'):
            self.assertNotIn(stale, html, f"Stale/forbidden token in web/index.html: {stale}")
        self.assertIn("dist/app.bundle.js", html)
        self.assertIn("data/dashboard_payload.js", html)
        self.assertEqual(html.count('id="sidebar-toggle-btn"'), 1)
        self.assertNotIn("sidebar-close-btn", html)
        self.assertNotIn("sidebar-reopen-float-btn", html)


if __name__ == "__main__":
    unittest.main()

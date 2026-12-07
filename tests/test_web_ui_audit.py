"""Regresi otomatis untuk aksesibilitas WCAG 2.2, kontras token, modularitas, dan integritas data web/."""

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _contrast(c1, c2):
    def lum(rgb):
        vals = [c / 255.0 for c in rgb]
        vals = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]

    l1, l2 = lum(_hex_to_rgb(c1)), lum(_hex_to_rgb(c2))
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


class _DomCheckParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.label_fors = set()
        self.controls = []
        self.svgs = []
        self.interactive_divs = []
        self.in_label = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "label":
            self.in_label = True
            if "for" in d:
                self.label_fors.add(d["for"])
        elif tag in ("input", "select", "textarea"):
            self.controls.append((d.get("id", ""), d.get("name", ""), self.in_label, d.get("aria-label", "")))
        elif tag == "svg":
            self.svgs.append((d.get("aria-hidden"), d.get("aria-label")))
        elif tag == "div" and "data-submarket" in d:
            self.interactive_divs.append(d)

    def handle_endtag(self, tag):
        if tag == "label":
            self.in_label = False


class TestWebUiQualityAndWcag(unittest.TestCase):
    def test_modular_loc_invariants(self):
        sources = list((WEB / "css").glob("*.css")) + list((WEB / "partials").glob("*.html")) + list((WEB / "src").rglob("*.js"))
        self.assertGreaterEqual(len(sources), 25)
        for path in sources:
            lines = len(path.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(lines, 150, f"Module exceeds 150 LOC ({lines}): {path}")
        self.assertLess(len((WEB / "partials" / "shell.html").read_text(encoding="utf-8").splitlines()), 80)
        self.assertLess(len((WEB / "src" / "app.js").read_text(encoding="utf-8").splitlines()), 80)

    def test_zero_cdn_slop_and_fabricated_claims(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        forbidden = (
            "cdn.tailwindcss.com",
            "images.unsplash.com",
            "Material+Symbols",
            "Inference: 34ms",
            "+8,4% YoY",
            "Skew: 0.04",
            "Median Error: 7.8%",
            "*funneling*",
            "*distribution-free",
            "transition-all",
            "animate-ping",
            "animate-pulse",
        )
        for token in forbidden:
            self.assertNotIn(token, html, f"Forbidden/fabricated token found in web/index.html: {token}")

    def test_dom_accessibility_semantics(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        parser = _DomCheckParser()
        parser.feed(html)

        self.assertEqual(len(parser.interactive_divs), 0, "Map markers must be native <button>, not <div>")
        self.assertGreater(len(parser.controls), 10)
        for cid, name, wrapped, aria_lbl in parser.controls:
            self.assertTrue(wrapped or (cid in parser.label_fors) or bool(aria_lbl), f"Unlabeled control: {cid}")
            self.assertTrue(bool(name), f"Missing name attribute on control: {cid}")
        for hidden, aria_lbl in parser.svgs:
            self.assertTrue(hidden == "true" or bool(aria_lbl), "SVG missing aria-hidden='true' or aria-label")

        self.assertIn('class="skip-link"', html)
        self.assertIn('role="tablist"', html)
        self.assertIn('aria-live="polite"', html)

    def test_wcag_aa_token_contrast(self):
        tokens = dict(re.findall(r"(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", (WEB / "css" / "tokens.css").read_text(encoding="utf-8")))
        text_pairs = [
            ("--text-primary", "--bg-surface", 4.5),
            ("--text-secondary", "--bg-surface", 4.5),
            ("--text-muted", "--bg-surface", 4.5),
            ("--text-muted", "--bg-subtle", 4.5),
            ("--text-on-accent", "--accent-primary", 4.5),
            ("--accent-primary", "--accent-tint", 4.5),
            ("--status-positive", "--status-positive-bg", 4.5),
            ("--status-warning", "--status-warning-bg", 4.5),
            ("--status-negative", "--status-negative-bg", 4.5),
            ("--status-info", "--status-info-bg", 4.5),
            ("--tier-entry", "--tier-entry-bg", 4.5),
            ("--tier-mid", "--tier-mid-bg", 4.5),
            ("--tier-luxury", "--tier-luxury-bg", 4.5),
            ("--text-on-dark-muted", "--bg-dark", 4.5),
            ("--border-control", "--bg-surface", 3.0),
        ]
        for fg, bg, req in text_pairs:
            ratio = _contrast(tokens[fg], tokens[bg])
            self.assertGreaterEqual(ratio, req, f"WCAG contrast fail {fg} on {bg}: {ratio:.2f}:1 < {req}:1")


if __name__ == "__main__":
    unittest.main()

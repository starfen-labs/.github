#!/usr/bin/env python3
"""Generate the Starfen profile banners and social preview image as SVG.

Outputs (relative to the brand directory):
    banner/starfen-banner-dark.svg
    banner/starfen-banner-light.svg
    social/starfen-social-preview.svg

Text is converted to outlines so the artwork renders the same everywhere:
GitHub displays README images through <img>, which cannot load web fonts.
The output is deterministic: the same fonts and library versions produce
byte-identical files.

Requirements: Python 3.9+, fonttools, uharfbuzz.
Typeface: Manrope (SIL Open Font License 1.1), static Bold (700) and
Medium (500) files in TTF or WOFF format, for example
files/manrope-latin-{700,500}-normal.woff from the @fontsource/manrope package.

Usage:
    python build_banners.py --bold manrope-latin-700-normal.woff \\
                            --medium manrope-latin-500-normal.woff
"""

from __future__ import annotations

import argparse
import io
import math
import random
from dataclasses import dataclass
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

BRAND_DIR = Path(__file__).resolve().parent.parent

# Brand constants. Keep in sync with assets/brand/README.md and logo/starfen.svg.
LAVENDER = "#8E9ACD"  # Aurora gradient start
SAGE = "#A3C8B3"  # Aurora gradient end
INK = "#292C35"
MARK_PATH = "M84 15 H39 Q14 15 14 40 V46 H47Z M16 85 H61 Q86 85 86 60 V54 H53Z"
MARK_BOX = (14.0, 15.0, 86.0, 85.0)  # visual bounds of MARK_PATH in its 100x100 viewBox

TITLE = "Starfen — Where intelligence lives freely."
EYEBROW = "OPEN AGENT ENVIRONMENT"
WORDMARK = "Starfen"
TAGLINE = "Where intelligence lives freely."


def num(value: float) -> str:
    """Format a coordinate compactly (two decimals, no trailing zeros)."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


# --- Typography ---------------------------------------------------------------


class Typeface:
    """A font that can shape text (HarfBuzz) and emit it as SVG outlines (fontTools)."""

    def __init__(self, path: Path):
        font = TTFont(str(path))
        font.flavor = None  # unwrap WOFF so HarfBuzz can read the same bytes
        data = io.BytesIO()
        font.save(data)
        raw = data.getvalue()
        self.font = TTFont(io.BytesIO(raw))
        self.hb_font = hb.Font(hb.Face(hb.Blob(raw)))
        self.upm = self.font["head"].unitsPerEm
        self.cap_height = self.font["OS/2"].sCapHeight
        self.glyph_set = self.font.getGlyphSet()
        self.glyph_order = self.font.getGlyphOrder()

    def cap(self, size: float) -> float:
        return self.cap_height * size / self.upm

    def _shape(self, text: str, size: float, tracking: float):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, {"kern": True, "liga": True})
        scale = size / self.upm
        pen_x, glyphs = 0.0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if info.codepoint == 0:
                raise SystemExit(f"Font is missing a glyph needed for {text!r}; use a Latin build of Manrope.")
            name = self.glyph_order[info.codepoint]
            glyphs.append((name, pen_x + pos.x_offset * scale, pos.y_offset * scale))
            pen_x += pos.x_advance * scale + tracking * size
        width = pen_x - tracking * size if glyphs else 0.0
        return glyphs, width

    def measure(self, text: str, size: float, tracking: float = 0.0) -> float:
        return self._shape(text, size, tracking)[1]

    def outline(self, text: str, size: float, x: float, baseline: float, tracking: float = 0.0) -> str:
        """Return SVG path data for `text` with its left edge at x and baseline at `baseline`."""
        glyphs, _ = self._shape(text, size, tracking)
        scale = size / self.upm
        pen = SVGPathPen(self.glyph_set, ntos=num)
        for name, gx, gy in glyphs:
            # Font units are y-up; SVG is y-down.
            self.glyph_set[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x + gx, baseline - gy)))
        return pen.getCommands()


# --- Themes -------------------------------------------------------------------


@dataclass(frozen=True)
class Theme:
    bg_top: str
    bg_bottom: str
    border: str
    border_opacity: float
    wordmark: str
    tagline: str
    eyebrow_from: str
    eyebrow_to: str
    star: str
    star_count: int
    star_opacity: tuple[float, float]
    sparkle_opacity: float
    glow_opacity: tuple[float, float]  # (lavender, sage) background glows
    ray_stops: tuple  # (offset, color, opacity), from the top of a curtain to its lower edge
    haze_opacity: float
    curtain_blur: str  # feGaussianBlur stdDeviation "x y"
    flicker: float  # 0..1, how much neighbouring rays differ in brightness
    mark_glow: float


DARK = Theme(
    bg_top="#0E1018",
    bg_bottom="#161A26",
    border="#FFFFFF",
    border_opacity=0.08,
    wordmark="#F3F5FA",
    tagline="#AEB6C8",
    eyebrow_from=LAVENDER,
    eyebrow_to=SAGE,
    star="#FFFFFF",
    star_count=110,
    star_opacity=(0.18, 0.85),
    sparkle_opacity=0.9,
    glow_opacity=(0.30, 0.16),
    ray_stops=(
        (0.0, LAVENDER, 0.0),
        (0.38, LAVENDER, 0.42),
        (0.76, SAGE, 0.80),
        (0.9, "#CFEBDB", 1.0),  # bright lower edge, as in a real aurora
        (1.0, SAGE, 0.0),
    ),
    haze_opacity=0.45,
    curtain_blur="1.8 7",
    flicker=1.0,
    mark_glow=0.38,
)

# On a light background the pastel brand colors need slightly deeper tints to stay visible.
LIGHT = Theme(
    bg_top="#FFFFFF",
    bg_bottom="#F6F7FB",
    border=INK,
    border_opacity=0.09,
    wordmark=INK,
    tagline="#5A6173",
    eyebrow_from="#6E7AB4",
    eyebrow_to="#6A9B80",
    star=LAVENDER,
    star_count=60,
    star_opacity=(0.18, 0.55),
    sparkle_opacity=0.75,
    glow_opacity=(0.24, 0.18),
    ray_stops=(
        (0.0, LAVENDER, 0.0),
        (0.42, "#7F8BC6", 0.40),
        (0.8, "#86B99B", 0.62),
        (0.92, "#74AA8C", 0.80),
        (1.0, "#74AA8C", 0.0),
    ),
    haze_opacity=0.22,
    curtain_blur="3.2 9",
    flicker=0.6,
    mark_glow=0.0,
)


# --- Scene pieces -------------------------------------------------------------


def defs(theme: Theme, width: int, height: int, radius: float) -> str:
    ray_stops = "\n".join(
        f'    <stop offset="{num(o)}" stop-color="{c}" stop-opacity="{num(a)}"/>' for o, c, a in theme.ray_stops
    )
    return f"""<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{theme.bg_top}"/>
    <stop offset="1" stop-color="{theme.bg_bottom}"/>
  </linearGradient>
  <linearGradient id="aurora" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="{LAVENDER}"/>
    <stop offset="100%" stop-color="{SAGE}"/>
  </linearGradient>
  <linearGradient id="eyebrow" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{theme.eyebrow_from}"/>
    <stop offset="1" stop-color="{theme.eyebrow_to}"/>
  </linearGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
{ray_stops}
  </linearGradient>
  <clipPath id="card"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>
  <filter id="glow" x="-60%" y="-60%" width="220%" height="220%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="64"/>
  </filter>
  <filter id="curtain" x="-10%" y="-30%" width="120%" height="160%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="{theme.curtain_blur}"/>
  </filter>
  <filter id="haze" x="-20%" y="-50%" width="140%" height="200%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="16"/>
  </filter>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="2"/>
  </filter>
  <filter id="markglow" x="-80%" y="-80%" width="260%" height="260%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="26"/>
  </filter>
</defs>"""


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def aurora_rays(seed: int, theme: Theme, spec: dict) -> str:
    """Vertical curtain rays whose lower edge follows the wavy line spec["base"](x).

    Each ray is a thin rect filled with the vertical #ray gradient, so the
    curtain fades out upwards and has a defined lower edge.
    """
    rng = random.Random(seed)
    x0, x1, step = spec["x0"], spec["x1"], spec["step"]
    rects = []
    x = x0
    while x <= x1:
        base = spec["base"](x)
        tall = spec["height"](x) * (0.82 + 0.3 * rng.random())
        wave = 0.25 * math.sin(x / 37.0) + 0.14 * math.sin(x / 11.0 + 1.7) + 0.12 * (rng.random() - 0.5)
        opacity = max(0.0, min(1.0, 0.6 + theme.flicker * wave))
        opacity *= smoothstep(x0, x0 + spec["fade_in"], x) * spec["opacity"]
        if opacity > 0.015:
            rects.append(
                f'<rect x="{num(x)}" y="{num(base - tall)}" width="{num(step * 0.72)}" '
                f'height="{num(tall + 14)}" fill="url(#ray)" opacity="{num(opacity)}"/>'
            )
        x += step
    return "\n".join(rects)


def curtains(theme: Theme, layers: list, haze_seed: int, haze_spec: dict, opacity: float = 1.0) -> str:
    """A blurred copy of one layer underneath (the glow), then the crisper curtain layers."""
    crisp = "\n".join(aurora_rays(seed, theme, spec) for seed, spec in layers)
    return f"""<g filter="url(#haze)" opacity="{num(theme.haze_opacity)}">
{aurora_rays(haze_seed, theme, haze_spec)}
</g>
<g filter="url(#curtain)" opacity="{num(opacity)}">
{crisp}
</g>"""


def stars(seed: int, theme: Theme, width: int, height: int, count: int, quiet: tuple) -> str:
    """Scatter stars, denser towards the top. Stars inside `quiet` (x0, y0, x1, y1) are dimmed."""
    rng = random.Random(seed)
    placed = []
    attempts = 0
    while len(placed) < count and attempts < count * 60:
        attempts += 1
        x = rng.uniform(8, width - 8)
        y = height * (rng.random() ** 1.35)
        if any((x - px) ** 2 + (y - py) ** 2 < 26**2 for px, py, *_ in placed):
            continue
        r = 0.6 + 0.5 * rng.random() if rng.random() < 0.82 else 1.1 + 0.7 * rng.random()
        lo, hi = theme.star_opacity
        a = lo + (hi - lo) * rng.random()
        qx0, qy0, qx1, qy1 = quiet
        if qx0 <= x <= qx1 and qy0 <= y <= qy1:
            a *= 0.25
        placed.append((x, y, r, a))
    return "\n".join(
        f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{theme.star}" opacity="{num(a)}"/>'
        for x, y, r, a in placed
    )


def sparkles(theme: Theme, points: list) -> str:
    """Four-pointed twinkles with a soft halo, at (x, y, size) points."""
    out = []
    for cx, cy, s in points:
        c = f"{num(cx)} {num(cy)}"
        d = (
            f"M{num(cx)} {num(cy - s)} Q{c} {num(cx + s)} {num(cy)} Q{c} {num(cx)} {num(cy + s)} "
            f"Q{c} {num(cx - s)} {num(cy)} Q{c} {num(cx)} {num(cy - s)}Z"
        )
        out.append(
            f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(s * 0.55)}" fill="{theme.star}" '
            f'opacity="{num(theme.sparkle_opacity * 0.45)}" filter="url(#soft)"/>'
        )
        out.append(f'<path d="{d}" fill="{theme.star}" opacity="{num(theme.sparkle_opacity)}"/>')
    return "\n".join(out)


def mark_width(height: float) -> float:
    bx0, by0, bx1, by1 = MARK_BOX
    return (bx1 - bx0) * height / (by1 - by0)


def mark(x: float, y: float, height: float, glow: float) -> str:
    """The Aurora mark with its visual top-left corner at (x, y), scaled to `height`."""
    bx0, by0, _, by1 = MARK_BOX
    scale = height / (by1 - by0)
    transform = f"translate({num(x - bx0 * scale)} {num(y - by0 * scale)}) scale({num(scale)})"
    shape = f'<path d="{MARK_PATH}" fill="url(#aurora)"/>'
    parts = []
    if glow > 0:
        parts.append(f'<g transform="{transform}" opacity="{num(glow)}" filter="url(#markglow)">{shape}</g>')
    parts.append(f'<g transform="{transform}">{shape}</g>')
    return "\n".join(parts)


def document(theme: Theme, width: int, height: int, radius: float, layers: list) -> str:
    border = ""
    if radius:
        border = (
            f'\n<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="{num(radius - 0.5)}" '
            f'fill="none" stroke="{theme.border}" stroke-opacity="{num(theme.border_opacity)}"/>'
        )
    body = "\n".join(layers)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
<title id="title">{TITLE}</title>
{defs(theme, width, height, radius)}
<g clip-path="url(#card)">
<rect width="{width}" height="{height}" fill="url(#bg)"/>
{body}
</g>{border}
</svg>
"""


# --- Compositions -------------------------------------------------------------


def banner(theme: Theme, bold: Typeface, medium: Typeface) -> str:
    """1280x400 profile banner: mark and text on the left, aurora on the right."""
    W, H, R = 1280, 400, 24
    eyebrow_size, eyebrow_track = 19, 0.24
    word_size, word_track = 116, -0.025
    tag_size = 33
    gap = 30

    # Stack eyebrow / wordmark / tagline by cap height and center the block.
    block = bold.cap(eyebrow_size) + gap + bold.cap(word_size) + gap + medium.cap(tag_size)
    top = (H - block) / 2 - 4
    eyebrow_base = top + bold.cap(eyebrow_size)
    word_base = eyebrow_base + gap + bold.cap(word_size)
    tag_base = word_base + gap + medium.cap(tag_size)

    left = 96
    text_x = left + mark_width(block) + 54
    tag_w = medium.measure(TAGLINE, tag_size)

    glow = f"""<g filter="url(#glow)">
<ellipse cx="1010" cy="40" rx="420" ry="120" fill="{LAVENDER}" opacity="{num(theme.glow_opacity[0])}"/>
<ellipse cx="1120" cy="225" rx="300" ry="90" fill="{SAGE}" opacity="{num(theme.glow_opacity[1])}"/>
</g>"""
    back = dict(
        x0=430, x1=1300, step=7, fade_in=360, opacity=0.38,
        base=lambda x: 150 - 0.05 * (x - 430) + 16 * math.sin(x / 120 + 0.6),
        height=lambda x: 110 + 40 * math.sin(x / 70 + 2.0),
    )
    front = dict(
        x0=780, x1=1300, step=5, fade_in=240, opacity=1.0,
        base=lambda x: 286 - 0.17 * (x - 780) + 26 * math.sin(x / 95 + 1.1) + 9 * math.sin(x / 31),
        height=lambda x: 150 + 50 * math.sin(x / 60 + 0.3),
    )
    text_area = (left - 20, top - 20, text_x + tag_w + 30, tag_base + 24)

    return document(theme, W, H, R, [
        glow,
        curtains(theme, [(3, back), (7, front)], 7, front),
        stars(20251214, theme, W, H, theme.star_count, text_area),
        sparkles(theme, [(1192, 64, 10), (968, 122, 6.5), (1236, 318, 5.5), (82, 342, 5)]),
        mark(left, top, block, theme.mark_glow),
        f'<path d="{bold.outline(EYEBROW, eyebrow_size, text_x + 2, eyebrow_base, eyebrow_track)}" fill="url(#eyebrow)"/>',
        f'<path d="{bold.outline(WORDMARK, word_size, text_x - 4, word_base, word_track)}" fill="{theme.wordmark}"/>',
        f'<path d="{medium.outline(TAGLINE, tag_size, text_x, tag_base)}" fill="{theme.tagline}"/>',
    ])


def social(theme: Theme, bold: Typeface, medium: Typeface) -> str:
    """1280x640 social preview (GitHub's recommended size), centered composition."""
    W, H = 1280, 640
    word_size, word_track = 132, -0.025
    tag_size = 38
    eyebrow_size, eyebrow_track = 22, 0.26
    mark_h, mark_top = 140, 138

    word_base = mark_top + mark_h + 52 + bold.cap(word_size)
    tag_base = word_base + 40 + medium.cap(tag_size)
    eyebrow_base = H - 64

    word_w = bold.measure(WORDMARK, word_size, word_track)
    tag_w = medium.measure(TAGLINE, tag_size)
    eyebrow_w = bold.measure(EYEBROW, eyebrow_size, eyebrow_track)

    glow = f"""<g filter="url(#glow)">
<ellipse cx="300" cy="40" rx="420" ry="130" fill="{LAVENDER}" opacity="{num(theme.glow_opacity[0])}"/>
<ellipse cx="1040" cy="90" rx="420" ry="140" fill="{SAGE}" opacity="{num(theme.glow_opacity[1])}"/>
</g>"""
    band = dict(
        x0=-20, x1=1300, step=5, fade_in=1, opacity=0.9,
        base=lambda x: 210 + 40 * math.sin(x / 170 + 0.4) + 10 * math.sin(x / 41),
        height=lambda x: 150 + 50 * math.sin(x / 63 + 0.9),
    )
    text_area = ((W - tag_w) / 2 - 30, mark_top - 30, (W + tag_w) / 2 + 30, tag_base + 30)

    return document(theme, W, H, 0, [
        glow,
        curtains(theme, [(11, band)], 11, band, opacity=0.75),
        stars(42, theme, W, H, int(theme.star_count * 1.4), text_area),
        sparkles(theme, [(1110, 120, 10), (176, 470, 7), (1046, 520, 5.5)]),
        mark((W - mark_width(mark_h)) / 2, mark_top, mark_h, theme.mark_glow),
        f'<path d="{bold.outline(WORDMARK, word_size, (W - word_w) / 2, word_base, word_track)}" fill="{theme.wordmark}"/>',
        f'<path d="{medium.outline(TAGLINE, tag_size, (W - tag_w) / 2, tag_base)}" fill="{theme.tagline}"/>',
        f'<path d="{bold.outline(EYEBROW, eyebrow_size, (W - eyebrow_w) / 2, eyebrow_base, eyebrow_track)}" fill="url(#eyebrow)"/>',
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bold", type=Path, required=True, help="Manrope Bold (700), TTF or WOFF")
    parser.add_argument("--medium", type=Path, required=True, help="Manrope Medium (500), TTF or WOFF")
    parser.add_argument("--out", type=Path, default=BRAND_DIR, help=f"brand directory (default: {BRAND_DIR})")
    args = parser.parse_args()

    bold, medium = Typeface(args.bold), Typeface(args.medium)
    outputs = {
        "banner/starfen-banner-dark.svg": banner(DARK, bold, medium),
        "banner/starfen-banner-light.svg": banner(LIGHT, bold, medium),
        "social/starfen-social-preview.svg": social(DARK, bold, medium),
    }
    for rel, svg in outputs.items():
        path = args.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path} ({len(svg.encode()) / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()

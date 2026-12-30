#!/usr/bin/env python3
"""
Generate original, Pro-grade animated GitHub Profile SVGs (Dark & Light modes)
for jairamr2026-eng — zero external dependencies, pure Python stdlib.

Usage:
  python scripts/generate_profile.py           # Render from profile.json
  python scripts/generate_profile.py --fetch   # Refresh live data from GitHub API first
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PROFILE_PATH = ROOT / "profile.json"
ASSETS_DIR = ROOT / "assets"
WIDTH = 860

MONO_FONT = "'JetBrains Mono','Fira Code','Cascadia Code',ui-monospace,SFMono-Regular,Menlo,Consolas,'Courier New',monospace"
SANS_FONT = "'Inter','Segoe UI',-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif"

# Crisp 5x5 pixel-matrix font for the LED wall sign
PIXEL_FONT: dict[str, list[str]] = {
    "A": [".###.", "#...#", "#####", "#...#", "#...#"],
    "B": ["####.", "#...#", "####.", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "####.", "#....", "#####"],
    "F": ["#####", "#....", "####.", "#....", "#...."],
    "G": [".####", "#....", "#..##", "#...#", ".####"],
    "H": ["#...#", "#...#", "#####", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "###..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "####.", "#....", "#...."],
    "Q": [".###.", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "####.", "#..#.", "#...#"],
    "S": [".####", "#....", ".###.", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", ".#.#.", "..#..", "..#..", "..#.."],
    "Z": ["#####", "...#.", "..#..", ".#...", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "..##.", ".#...", "#####"],
    "3": ["####.", "....#", ".###.", "....#", "####."],
    "4": ["#..#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "####."],
    "6": [".###.", "#....", "####.", "#...#", ".###."],
    "7": ["#####", "...#.", "..#..", ".#...", ".#..."],
    "8": [".###.", "#...#", ".###.", "#...#", ".###."],
    "9": [".###.", "#...#", ".####", "....#", ".###."],
    "-": [".....", ".....", ".###.", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", "#####"],
    ".": [".....", ".....", ".....", ".....", "..#.."],
    " ": [".....", ".....", ".....", ".....", "....."],
}


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def clamp_text(text: str, max_len: int) -> str:
    s = " ".join(str(text).split())
    if len(s) <= max_len:
        return s
    return s[: max(1, max_len - 1)].rstrip() + "…"


def wrap_lines(text: str, max_chars: int, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        candidate = f"{cur} {w}".strip()
        if len(candidate) <= max_chars:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == max_lines - 1:
                break
    if cur and len(lines) < max_lines:
        # Append remaining words cleanly if truncated
        lines.append(clamp_text(cur, max_chars))
    used_len = sum(len(x.split()) for x in lines)
    if used_len < len(words) and lines:
        lines[-1] = clamp_text(lines[-1] + " " + " ".join(words[used_len:]), max_chars)
    return lines or [""]


def theme_palette(mode: str, cfg: dict[str, Any]) -> dict[str, str]:
    if mode == "dark":
        return {
            "mode": "dark",
            "bg": "#0b1018",
            "card": "#0f1623",
            "card2": "#131c2c",
            "border": "#1e2a3d",
            "border_hi": "#2d405c",
            "text": "#e6edf3",
            "muted": "#8b9bb0",
            "dim": "#5c6d84",
            "accent": cfg.get("accent_dark", "#34d399"),
            "accent_soft": "#0e2e26",
            "secondary": cfg.get("secondary_dark", "#38bdf8"),
            "amber": "#fbbf24",
            "violet": "#a78bfa",
            "rose": "#fb7185",
            "titlebar": "#111927",
            "pill_bg": "#162235",
            # Room scene colors (Cozy Midnight Pixel Studio)
            "wall_top": "#161f33",
            "wall_bot": "#0f1626",
            "wainscot": "#121b2d",
            "wainscot_line": "#1d2a42",
            "floor_a": "#1e1616",
            "floor_b": "#251c1b",
            "floor_line": "#140e0e",
            "rug": "#1a2838",
            "rug_border": "#263c54",
            "rug_stripe": "#34d399",
            "sky_top": "#070c1a",
            "sky_bot": "#18284a",
            "sky_accent": "#fde68a",
            "city": "#0b1222",
            "city_lit": "#fbbf24",
            "cloud": "#233554",
            "win_frame": "#2b374d",
            "win_sill": "#384661",
            "beam": "#38bdf8",
            "beam_op": "0.06",
            "desk_top": "#3a2920",
            "desk_front": "#281c16",
            "desk_leg": "#1a1f2b",
            "shelf": "#31231b",
            "shelf_back": "#141010",
            "chair": "#252f42",
            "chair_hi": "#34425c",
            "monitor_bezel": "#18202c",
            "monitor_screen": "#090f17",
            "monitor_glow": "#34d399",
            "lamp_body": "#c4a35a",
            "lamp_glow": "#fbbf24",
            "lamp_op": "0.14",
            "mug": "#e2e8f0",
            "steam": "#cbd5e1",
            "cat_main": "#e08b4c",
            "cat_dark": "#b8642d",
            "cat_belly": "#f6cba1",
            "cushion": "#2c3f59",
            "pot": "#9a4b38",
            "leaf_a": "#22c55e",
            "leaf_b": "#15803d",
            "sign_bg": "#0a1019",
            "sign_frame": "#334155",
            "sign_on": "#34d399",
            "sign_off": "#13202d",
            "clock_face": "#162030",
            "clock_rim": "#3e4e68",
            "clock_hand": "#e6edf3",
            # Heatmap levels
            "hm0": "#151d2a",
            "hm1": "#0f3d2e",
            "hm2": "#166549",
            "hm3": "#22a06b",
            "hm4": "#34d399",
        }
    return {
        "mode": "light",
        "bg": "#f6f8fa",
        "card": "#ffffff",
        "card2": "#f2f5f9",
        "border": "#d8e0ea",
        "border_hi": "#b7c4d4",
        "text": "#17202c",
        "muted": "#536275",
        "dim": "#7c8a9d",
        "accent": cfg.get("accent_light", "#059669"),
        "accent_soft": "#e6f7f1",
        "secondary": cfg.get("secondary_light", "#0284c7"),
        "amber": "#d97706",
        "violet": "#7c3aed",
        "rose": "#e11d48",
        "titlebar": "#eef2f7",
        "pill_bg": "#ebf0f5",
        # Room scene colors (Sunlit Morning Studio)
        "wall_top": "#edf2f8",
        "wall_bot": "#dfe7f1",
        "wainscot": "#d2dce8",
        "wainscot_line": "#c0cddc",
        "floor_a": "#caa682",
        "floor_b": "#d4b290",
        "floor_line": "#b08a64",
        "rug": "#3b5670",
        "rug_border": "#2a4158",
        "rug_stripe": "#34d399",
        "sky_top": "#60a5fa",
        "sky_bot": "#bae6fd",
        "sky_accent": "#facc15",
        "city": "#7aa5c9",
        "city_lit": "#e0f2fe",
        "cloud": "#f8fafc",
        "win_frame": "#475569",
        "win_sill": "#cbd5e1",
        "beam": "#fef08a",
        "beam_op": "0.18",
        "desk_top": "#7d553a",
        "desk_front": "#61412b",
        "desk_leg": "#334155",
        "shelf": "#6f4d35",
        "shelf_back": "#4c3525",
        "chair": "#334155",
        "chair_hi": "#475569",
        "monitor_bezel": "#1e293b",
        "monitor_screen": "#0d1520",
        "monitor_glow": "#10b981",
        "lamp_body": "#b45309",
        "lamp_glow": "#fbbf24",
        "lamp_op": "0.06",
        "mug": "#ffffff",
        "steam": "#94a3b8",
        "cat_main": "#e68a44",
        "cat_dark": "#bd6324",
        "cat_belly": "#fde3c8",
        "cushion": "#3b5670",
        "pot": "#b4533c",
        "leaf_a": "#16a34a",
        "leaf_b": "#15803d",
        "sign_bg": "#111926",
        "sign_frame": "#475569",
        "sign_on": "#34d399",
        "sign_off": "#1e293b",
        "clock_face": "#ffffff",
        "clock_rim": "#475569",
        "clock_hand": "#1e293b",
        # Heatmap levels
        "hm0": "#e7ecf2",
        "hm1": "#b8ebd6",
        "hm2": "#6ad3a8",
        "hm3": "#22b07a",
        "hm4": "#059669",
    }


def render_pixel_sign_matrix(text: str, cx: float, cy: float, p: dict[str, str]) -> tuple[str, float, float]:
    """Render crisp 5x5 pixel-matrix LED glyphs centered at (cx, cy)."""
    clean = (text or "DEV").upper()[:12]
    px = 5
    gap = 1
    step = px + gap
    char_gap = 6
    char_w = 5 * step - gap
    total_w = len(clean) * char_w + max(0, len(clean) - 1) * char_gap
    total_h = 5 * step - gap
    box_w = total_w + 34
    box_h = total_h + 22
    x0 = cx - total_w / 2
    y0 = cy - total_h / 2

    parts = [
        f'<rect x="{cx - box_w/2:.1f}" y="{cy - box_h/2:.1f}" width="{box_w:.1f}" height="{box_h:.1f}" rx="6" fill="{p["sign_bg"]}" stroke="{p["sign_frame"]}" stroke-width="2.5"/>',
        f'<rect x="{cx - box_w/2 + 4:.1f}" y="{cy - box_h/2 + 4:.1f}" width="{box_w - 8:.1f}" height="{box_h - 8:.1f}" rx="4" fill="none" stroke="{p["sign_on"]}" stroke-width="0.8" opacity="0.28"/>',
    ]

    # Ambient tiny status LED dot on upper-right of bezel
    parts.append(
        f'<circle cx="{cx + box_w/2 - 10:.1f}" cy="{cy - box_h/2 + 9:.1f}" r="2.2" fill="{p["sign_on"]}" class="blink-soft"/>'
    )

    # Glyphs
    glyphs: list[str] = []
    for i, ch in enumerate(clean):
        bitmap = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        gx = x0 + i * (char_w + char_gap)
        for r, row in enumerate(bitmap):
            for c, bit in enumerate(row):
                rx = gx + c * step
                ry = y0 + r * step
                if bit == "#":
                    glyphs.append(
                        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{px}" height="{px}" rx="1" fill="{p["sign_on"]}"/>'
                    )
                else:
                    glyphs.append(
                        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{px}" height="{px}" rx="1" fill="{p["sign_off"]}" opacity="0.55"/>'
                    )

    parts.append(f'<g class="led-glow" filter="url(#softGlow)">{"".join(glyphs)}</g>')
    return "\n  ".join(parts), box_w, box_h


def build_room_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    H = 360
    sign_text = cfg.get("wall_sign") or cfg.get("display_name") or cfg["username"]
    sign_svg, sign_w, sign_h = render_pixel_sign_matrix(sign_text, 430, 62, p)
    sign_top = 62 - sign_h / 2

    # Build floor planks
    planks = []
    for i, y in enumerate(range(254, 336, 16)):
        fill = p["floor_a"] if i % 2 == 0 else p["floor_b"]
        planks.append(f'<rect x="0" y="{y}" width="{WIDTH}" height="16" fill="{fill}"/>')
        planks.append(f'<line x1="0" y1="{y}" x2="{WIDTH}" y2="{y}" stroke="{p["floor_line"]}" stroke-width="1" opacity="0.55"/>')
        offset = (i % 3) * 58
        for x in range(offset, WIDTH, 145):
            planks.append(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+16}" stroke="{p["floor_line"]}" stroke-width="1" opacity="0.45"/>')

    # Wainscot vertical seams
    wainscot = []
    for x in range(0, WIDTH, 44):
        wainscot.append(f'<line x1="{x}" y1="196" x2="{x}" y2="254" stroke="{p["wainscot_line"]}" stroke-width="1" opacity="0.45"/>')

    # Window sky details
    if mode == "dark":
        stars = [
            (72, 68, 2.0, 0.0), (105, 58, 1.5, 0.6), (138, 82, 2.0, 1.2),
            (168, 62, 1.5, 0.3), (192, 95, 1.8, 1.5), (90, 118, 1.4, 0.9),
            (152, 110, 1.5, 1.8), (118, 140, 1.2, 0.4), (62, 102, 1.5, 1.1),
        ]
        sky_deco = [
            f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="#e2e8f0" class="twinkle" style="animation-delay:{d}s"/>'
            for sx, sy, sr, d in stars
        ]
        # True transparent crescent moon via SVG mask
        sky_deco.append('<circle cx="176" cy="86" r="19" fill="#fde68a" opacity="0.16"/>')
        sky_deco.append('<circle cx="176" cy="86" r="12" fill="#fde68a" mask="url(#moonMask)"/>')
    else:
        sky_deco = [
            '<circle cx="174" cy="84" r="24" fill="#fde047" opacity="0.22" class="sun-pulse"/>',
            '<circle cx="174" cy="84" r="14" fill="#facc15"/>',
            '<circle cx="174" cy="84" r="10" fill="#fef08a"/>',
        ]

    # Clouds inside window
    clouds = (
        f'<g class="cloud-a">'
        f'<rect x="64" y="102" width="38" height="8" rx="4" fill="{p["cloud"]}" opacity="0.82"/>'
        f'<rect x="72" y="96" width="22" height="8" rx="4" fill="{p["cloud"]}" opacity="0.82"/>'
        f'</g>'
        f'<g class="cloud-b">'
        f'<rect x="136" y="128" width="44" height="8" rx="4" fill="{p["cloud"]}" opacity="0.65"/>'
        f'<rect x="148" y="122" width="20" height="8" rx="4" fill="{p["cloud"]}" opacity="0.65"/>'
        f'</g>'
    )

    # Tiny city skyline inside window
    buildings = [
        (52, 166, 20, 32), (74, 152, 24, 46), (100, 162, 18, 36),
        (120, 146, 28, 52), (150, 158, 22, 40), (174, 148, 28, 50),
        (202, 164, 22, 34),
    ]
    skyline = []
    for bx, by, bw, bh in buildings:
        skyline.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{p["city"]}"/>')
        for wy in range(by + 6, by + bh - 6, 8):
            for wx in range(bx + 4, bx + bw - 5, 7):
                if (wx * 7 + wy * 3) % 5 in (0, 2):
                    skyline.append(
                        f'<rect x="{wx}" y="{wy}" width="3" height="4" fill="{p["city_lit"]}" opacity="{"0.85" if mode=="dark" else "0.5"}"/>'
                    )

    # Scrolling terminal lines for main monitor (always light-on-dark screen!)
    raw_lines = cfg.get("monitor_lines") or ["> git status", "clean working tree"]
    scroll_lines = list(raw_lines) + list(raw_lines)  # duplicate for seamless loop
    line_svg = []
    for i, ln in enumerate(scroll_lines):
        ly = 148 + i * 11
        color = "#34d399" if ln.startswith(">") or ln.startswith("+") or ln.startswith("OK") else (
            "#38bdf8" if ln.startswith("M ") else "#dbe7f3"
        )
        opacity = "0.96" if i % 2 == 0 else "0.84"
        line_svg.append(
            f'<text x="328" y="{ly}" font-family="{MONO_FONT}" font-size="7.6" fill="{color}" opacity="{opacity}">{esc(clamp_text(ln, 30))}</text>'
        )

    # Dynamic language bookshelf (3 shelves!)
    langs = cfg.get("languages") or [{"name": "JS", "pct": 100, "color": "#f7df1e"}]
    # Distribute ~10 books per row weighted by language
    top_books_colors = [
        langs[0]["color"],
        langs[0]["color"],
        langs[1]["color"] if len(langs) > 1 else "#38bdf8",
        langs[0]["color"],
        langs[1]["color"] if len(langs) > 1 else "#a78bfa",
        langs[2]["color"] if len(langs) > 2 else "#34d399",
        langs[3]["color"] if len(langs) > 3 else "#e34c26",
        langs[0]["color"],
        langs[1]["color"] if len(langs) > 1 else "#3178c6",
    ]
    mid_books_colors = ["#64748b", langs[0]["color"], "#f59e0b", langs[1]["color"] if len(langs) > 1 else "#38bdf8", "#a78bfa", langs[2]["color"] if len(langs) > 2 else "#22c55e", "#ec4899"]

    shelf_svg = []
    # Shelf frame (x=642..804, y=72..226)
    shelf_svg.append(f'<rect x="642" y="72" width="162" height="156" rx="4" fill="{p["shelf"]}" stroke="{p["floor_line"]}" stroke-width="1.5"/>')
    for sy in (78, 126, 174):
        shelf_svg.append(f'<rect x="648" y="{sy}" width="150" height="42" fill="{p["shelf_back"]}"/>')

    # Row 1 books (dynamic language colors)
    bx = 654
    for idx, col in enumerate(top_books_colors):
        bw = 9 + (idx % 3) * 2
        bh = 28 + (idx % 4) * 2.5
        if idx == 5:
            # Slight lean
            shelf_svg.append(
                f'<rect x="{bx}" y="{120 - bh:.1f}" width="{bw}" height="{bh:.1f}" rx="1" fill="{col}" transform="rotate(8 {bx} 120)" opacity="0.95"/>'
            )
            bx += bw + 6
        else:
            shelf_svg.append(f'<rect x="{bx}" y="{120 - bh:.1f}" width="{bw}" height="{bh:.1f}" rx="1" fill="{col}" opacity="0.95"/>')
            shelf_svg.append(f'<rect x="{bx + 2}" y="{120 - bh + 5:.1f}" width="{bw - 4}" height="2" fill="#000" opacity="0.22"/>')
            bx += bw + 3

    # Row 2 books + mini cactus prop
    bx = 654
    for idx, col in enumerate(mid_books_colors):
        bw = 10 + (idx % 2) * 3
        bh = 26 + ((idx + 1) % 3) * 4
        shelf_svg.append(f'<rect x="{bx}" y="{168 - bh:.1f}" width="{bw}" height="{bh:.1f}" rx="1" fill="{col}" opacity="0.92"/>')
        bx += bw + 3
    # Tiny succulent on shelf row 2
    shelf_svg.append(f'<rect x="764" y="156" width="18" height="12" rx="2" fill="{p["pot"]}"/>')
    shelf_svg.append(f'<rect x="769" y="142" width="8" height="14" rx="4" fill="{p["leaf_a"]}"/>')
    shelf_svg.append(f'<rect x="764" y="146" width="6" height="8" rx="3" fill="{p["leaf_b"]}"/>')
    shelf_svg.append(f'<rect x="776" y="147" width="6" height="7" rx="3" fill="{p["leaf_b"]}"/>')

    # Row 3: Pixel Trophy/Star (reflects stars), miniature box, stacked books
    stars_count = cfg.get("stats", {}).get("stars", 0)
    shelf_svg.append(f'<rect x="656" y="206" width="38" height="10" rx="1" fill="{langs[0]["color"]}"/>')
    shelf_svg.append(f'<rect x="660" y="197" width="32" height="9" rx="1" fill="{langs[1]["color"] if len(langs) > 1 else "#38bdf8"}"/>')
    # Trophy pedestal
    shelf_svg.append(f'<rect x="716" y="211" width="18" height="5" fill="{p["amber"]}"/>')
    shelf_svg.append(f'<rect x="723" y="204" width="4" height="7" fill="{p["amber"]}"/>')
    shelf_svg.append(f'<path d="M716 190 h18 v8 q0 7 -9 7 q-9 0 -9 -7 z" fill="{p["amber"]}"/>')
    shelf_svg.append(f'<text x="725" y="199" text-anchor="middle" font-family="{MONO_FONT}" font-size="6.5" font-weight="700" fill="#1a1206">{min(99, stars_count)}</text>')
    # Mini globe / cube
    shelf_svg.append(f'<rect x="758" y="198" width="18" height="18" rx="2" fill="{p["secondary"]}" opacity="0.85"/>')
    shelf_svg.append(f'<rect x="758" y="198" width="6" height="6" fill="{p["accent"]}"/>')
    shelf_svg.append(f'<rect x="770" y="204" width="6" height="6" fill="{p["amber"]}"/>')
    shelf_svg.append(f'<rect x="764" y="210" width="6" height="6" fill="{p["rose"]}"/>')

    # Side mini monitor language bars
    side_bars = []
    for idx, lg in enumerate(langs[:4]):
        pct = max(4.0, min(100.0, float(lg.get("pct", 0))))
        w_bar = max(4.0, pct * 0.44)
        by = 160 + idx * 9
        side_bars.append(f'<rect x="525" y="{by}" width="44" height="5" rx="2" fill="{p["border"]}" opacity="0.45"/>')
        side_bars.append(f'<rect x="525" y="{by}" width="{w_bar:.1f}" height="5" rx="2" fill="{lg["color"]}"/>')

    # Bottom status line
    stats = cfg.get("stats", {})
    top_langs_lbl = " · ".join(
        f'{lg["name"]} {int(round(lg["pct"]))}%' for lg in langs[:2]
    )
    status_left = f'@{cfg["username"]} · {cfg.get("bio", "")} · {top_langs_lbl}'
    status_right = f'PIXEL STUDIO  ·  {stats.get("contributions", 0)} CONTRIBS'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="{esc(cfg.get("display_name", cfg["username"]))} Pixel Studio">
  <defs>
    <linearGradient id="wallGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p["wall_top"]}"/>
      <stop offset="100%" stop-color="{p["wall_bot"]}"/>
    </linearGradient>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p["sky_top"]}"/>
      <stop offset="100%" stop-color="{p["sky_bot"]}"/>
    </linearGradient>
    <linearGradient id="monitorGlow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p["monitor_glow"]}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{p["monitor_glow"]}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="lampCone" cx="50%" cy="10%" r="75%">
      <stop offset="0%" stop-color="{p["lamp_glow"]}" stop-opacity="{p["lamp_op"]}"/>
      <stop offset="100%" stop-color="{p["lamp_glow"]}" stop-opacity="0"/>
    </radialGradient>
    <filter id="softGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="cardClip">
      <rect x="0" y="0" width="{WIDTH}" height="{H}" rx="16"/>
    </clipPath>
    <clipPath id="windowClip">
      <rect x="52" y="48" width="172" height="150" rx="2"/>
    </clipPath>
    <clipPath id="screenClip">
      <rect x="322" y="139" width="180" height="63" rx="1"/>
    </clipPath>
    <mask id="moonMask">
      <rect x="150" y="60" width="52" height="52" fill="#ffffff"/>
      <circle cx="182" cy="82" r="10.5" fill="#000000"/>
    </mask>
  </defs>

  <style>
    .twinkle {{ animation: twinkle 3.2s ease-in-out infinite; }}
    .sun-pulse {{ animation: sunPulse 4.5s ease-in-out infinite; transform-origin: 174px 84px; }}
    .cloud-a {{ animation: cloudA 18s linear infinite; }}
    .cloud-b {{ animation: cloudB 24s linear infinite; }}
    .led-glow {{ animation: ledPulse 3.6s ease-in-out infinite; }}
    .blink-soft {{ animation: blinkSoft 1.8s steps(2, start) infinite; }}
    .code-scroll {{ animation: codeScroll 14s linear infinite; }}
    .steam-1 {{ animation: steamRise 3.2s ease-in-out infinite; }}
    .steam-2 {{ animation: steamRise 3.2s ease-in-out infinite 1.1s; }}
    .steam-3 {{ animation: steamRise 3.2s ease-in-out infinite 2.1s; }}
    .plant-sway {{ animation: sway 4.8s ease-in-out infinite; transform-origin: 266px 266px; }}
    .cat-breathe {{ animation: breathe 3.4s ease-in-out infinite; transform-origin: 726px 294px; }}
    .cat-tail {{ animation: tailWag 2.8s ease-in-out infinite; transform-origin: 758px 298px; }}
    .zzz-1 {{ animation: floatZ 3.6s ease-out infinite; }}
    .zzz-2 {{ animation: floatZ 3.6s ease-out infinite 1.2s; }}
    .zzz-3 {{ animation: floatZ 3.6s ease-out infinite 2.4s; }}
    .rgb-strip {{ animation: rgbHue 6s ease-in-out infinite; }}
    .sec-hand {{ animation: tick 60s steps(60, end) infinite; transform-origin: 582px 66px; }}

    @keyframes twinkle {{ 0%,100% {{ opacity: .28; }} 50% {{ opacity: 1; }} }}
    @keyframes sunPulse {{ 0%,100% {{ transform: scale(1); opacity: .22; }} 50% {{ transform: scale(1.16); opacity: .34; }} }}
    @keyframes cloudA {{ 0% {{ transform: translateX(-80px); }} 100% {{ transform: translateX(185px); }} }}
    @keyframes cloudB {{ 0% {{ transform: translateX(100px); }} 100% {{ transform: translateX(-160px); }} }}
    @keyframes ledPulse {{ 0%,92%,100% {{ opacity: 1; }} 94% {{ opacity: .82; }} 96% {{ opacity: .98; }} }}
    @keyframes blinkSoft {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: .22; }} }}
    @keyframes codeScroll {{ 0% {{ transform: translateY(0px); }} 100% {{ transform: translateY(-{len(raw_lines) * 11}px); }} }}
    @keyframes steamRise {{ 0% {{ transform: translateY(0px) translateX(0px); opacity: 0; }} 25% {{ opacity: .65; }} 100% {{ transform: translateY(-22px) translateX(4px); opacity: 0; }} }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(-2deg); }} 50% {{ transform: rotate(2.4deg); }} }}
    @keyframes breathe {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(1.06); }} }}
    @keyframes tailWag {{ 0%,100% {{ transform: rotate(-6deg); }} 50% {{ transform: rotate(10deg); }} }}
    @keyframes floatZ {{ 0% {{ transform: translate(0, 0) scale(.85); opacity: 0; }} 25% {{ opacity: .95; }} 100% {{ transform: translate(12px, -32px) scale(1.15); opacity: 0; }} }}
    @keyframes rgbHue {{ 0%,100% {{ fill: {p["accent"]}; }} 50% {{ fill: {p["secondary"]}; }} }}
    @keyframes tick {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
  </style>

  <g clip-path="url(#cardClip)">
    <!-- Wall & wainscoting -->
    <rect x="0" y="0" width="{WIDTH}" height="254" fill="url(#wallGrad)"/>
    <rect x="0" y="196" width="{WIDTH}" height="58" fill="{p["wainscot"]}"/>
    <rect x="0" y="194" width="{WIDTH}" height="3" fill="{p["wainscot_line"]}"/>
    {"".join(wainscot)}

    <!-- Floorboards -->
    {"".join(planks)}
    <rect x="0" y="252" width="{WIDTH}" height="3" fill="{p["floor_line"]}" opacity="0.7"/>

    <!-- Window light beam on floor -->
    <polygon points="52,198 224,198 292,334 10,334" fill="{p["beam"]}" opacity="{p["beam_op"]}"/>

    <!-- Rug -->
    <rect x="278" y="284" width="332" height="44" rx="8" fill="{p["rug"]}" stroke="{p["rug_border"]}" stroke-width="2"/>
    <rect x="290" y="291" width="308" height="30" rx="5" fill="none" stroke="{p["rug_stripe"]}" stroke-width="1" stroke-dasharray="6 4" opacity="0.38"/>

    <!-- Window -->
    <rect x="46" y="42" width="184" height="162" rx="4" fill="{p["win_frame"]}"/>
    <g clip-path="url(#windowClip)">
      <rect x="52" y="48" width="172" height="150" fill="url(#skyGrad)"/>
      {"".join(sky_deco)}
      {clouds}
      {"".join(skyline)}
    </g>
    <!-- Window mullions -->
    <rect x="136" y="48" width="4" height="150" fill="{p["win_frame"]}"/>
    <rect x="52" y="120" width="172" height="4" fill="{p["win_frame"]}"/>
    <rect x="38" y="198" width="200" height="9" rx="3" fill="{p["win_sill"]}"/>

    <!-- LED Wall Sign hanging chains -->
    <line x1="{430 - sign_w/2 + 26:.1f}" y1="0" x2="{430 - sign_w/2 + 26:.1f}" y2="{sign_top:.1f}" stroke="{p["sign_frame"]}" stroke-width="2" stroke-dasharray="3 2"/>
    <line x1="{430 + sign_w/2 - 26:.1f}" y1="0" x2="{430 + sign_w/2 - 26:.1f}" y2="{sign_top:.1f}" stroke="{p["sign_frame"]}" stroke-width="2" stroke-dasharray="3 2"/>
    {sign_svg}

    <!-- Wall Clock -->
    <circle cx="582" cy="66" r="21" fill="{p["clock_rim"]}"/>
    <circle cx="582" cy="66" r="17" fill="{p["clock_face"]}"/>
    <line x1="582" y1="52" x2="582" y2="55" stroke="{p["dim"]}" stroke-width="1.5"/>
    <line x1="582" y1="77" x2="582" y2="80" stroke="{p["dim"]}" stroke-width="1.5"/>
    <line x1="568" y1="66" x2="571" y2="66" stroke="{p["dim"]}" stroke-width="1.5"/>
    <line x1="593" y1="66" x2="596" y2="66" stroke="{p["dim"]}" stroke-width="1.5"/>
    <line x1="582" y1="66" x2="575" y2="58" stroke="{p["clock_hand"]}" stroke-width="2.2" stroke-linecap="round"/>
    <line x1="582" y1="66" x2="590" y2="61" stroke="{p["clock_hand"]}" stroke-width="1.6" stroke-linecap="round"/>
    <line x1="582" y1="66" x2="582" y2="53" stroke="{p["accent"]}" stroke-width="1.1" stroke-linecap="round" class="sec-hand"/>
    <circle cx="582" cy="66" r="2" fill="{p["accent"]}"/>

    <!-- Bookshelf (Dynamic Languages!) -->
    {"".join(shelf_svg)}

    <!-- Potted Floor Plant -->
    <g class="plant-sway">
      <path d="M264 252 Q244 226 248 212 Q264 224 267 252 Z" fill="{p["leaf_b"]}"/>
      <path d="M267 252 Q288 228 286 210 Q268 224 265 252 Z" fill="{p["leaf_a"]}"/>
      <path d="M266 250 Q258 216 266 198 Q276 216 268 250 Z" fill="{p["leaf_a"]}"/>
      <path d="M263 254 Q236 242 234 228 Q254 236 265 254 Z" fill="{p["leaf_a"]}"/>
      <path d="M269 254 Q294 244 294 232 Q278 238 267 254 Z" fill="{p["leaf_b"]}"/>
    </g>
    <polygon points="246,254 286,254 280,290 252,290" fill="{p["pot"]}"/>
    <rect x="242" y="250" width="48" height="8" rx="2" fill="{p["pot"]}"/>
    <rect x="242" y="250" width="48" height="3" rx="1" fill="#ffffff" opacity="0.14"/>

    <!-- Desk Lamp Glow -->
    <polygon points="562,158 614,158 634,228 538,228" fill="url(#lampCone)"/>

    <!-- Desk Legs & Surface -->
    <rect x="294" y="226" width="12" height="72" fill="{p["desk_leg"]}"/>
    <rect x="596" y="226" width="12" height="72" fill="{p["desk_leg"]}"/>
    <rect x="286" y="218" width="332" height="10" rx="2" fill="{p["desk_top"]}"/>
    <rect x="286" y="226" width="332" height="8" fill="{p["desk_front"]}"/>
    <!-- RGB subtle front edge strip -->
    <rect x="330" y="225" width="196" height="2" rx="1" class="rgb-strip" opacity="0.7"/>

    <!-- Main Monitor glow on desk -->
    <ellipse cx="412" cy="218" rx="92" ry="10" fill="url(#monitorGlow)"/>

    <!-- Main Monitor Stand + Frame -->
    <rect x="404" y="206" width="16" height="13" fill="{p["monitor_bezel"]}"/>
    <rect x="386" y="215" width="52" height="4" rx="2" fill="{p["monitor_bezel"]}"/>
    <rect x="316" y="124" width="192" height="84" rx="5" fill="{p["monitor_bezel"]}" stroke="{p["border_hi"]}" stroke-width="1"/>
    <rect x="322" y="130" width="180" height="72" rx="2" fill="{p["monitor_screen"]}"/>
    <!-- Tiny screen header bar -->
    <rect x="322" y="130" width="180" height="9" rx="1" fill="#0d1726"/>
    <circle cx="328" cy="134.5" r="1.7" fill="#fb7185"/>
    <circle cx="334" cy="134.5" r="1.7" fill="#fbbf24"/>
    <circle cx="340" cy="134.5" r="1.7" fill="#34d399"/>
    <text x="496" y="136.8" text-anchor="end" font-family="{MONO_FONT}" font-size="5.5" fill="#34d399">LIVE LOG</text>
    <g clip-path="url(#screenClip)">
      <g class="code-scroll">
        {"".join(line_svg)}
      </g>
    </g>
    <!-- CRT shine diagonal -->
    <polygon points="322,130 375,130 342,202 322,202" fill="#ffffff" opacity="0.03"/>

    <!-- Side Vertical Monitor (Language Bars) -->
    <rect x="542" y="206" width="10" height="12" fill="{p["monitor_bezel"]}"/>
    <rect x="532" y="215" width="30" height="4" rx="1.5" fill="{p["monitor_bezel"]}"/>
    <rect x="518" y="140" width="58" height="68" rx="4" fill="{p["monitor_bezel"]}" stroke="{p["border_hi"]}" stroke-width="1"/>
    <rect x="522" y="144" width="50" height="60" rx="2" fill="{p["monitor_screen"]}"/>
    <text x="547" y="154" text-anchor="middle" font-family="{MONO_FONT}" font-size="5.5" fill="{p["muted"]}">STACK</text>
    {"".join(side_bars)}
    <circle cx="527" cy="198" r="2" fill="{p["accent"]}" class="blink-soft"/>
    <text x="533" y="200" font-family="{MONO_FONT}" font-size="5.2" fill="{p["accent"]}">OK</text>

    <!-- Desk Lamp (Right side of desk) -->
    <rect x="585" y="214" width="22" height="5" rx="2" fill="{p["lamp_body"]}"/>
    <line x1="596" y1="214" x2="603" y2="180" stroke="{p["lamp_body"]}" stroke-width="3" stroke-linecap="round"/>
    <line x1="603" y1="180" x2="588" y2="158" stroke="{p["lamp_body"]}" stroke-width="3" stroke-linecap="round"/>
    <path d="M574 162 L599 162 L593 150 L580 150 Z" fill="{p["lamp_body"]}"/>
    <ellipse cx="586.5" cy="162" rx="10" ry="2.2" fill="{p["lamp_glow"]}"/>

    <!-- Coffee Mug + Rising Steam -->
    <rect x="298" y="204" width="14" height="14" rx="2" fill="{p["mug"]}"/>
    <path d="M312 207 q5 0 5 4 q0 4 -5 4" fill="none" stroke="{p["mug"]}" stroke-width="2"/>
    <path d="M302 201 q-2 -4 1 -7 q2 -3 0 -6" fill="none" stroke="{p["steam"]}" stroke-width="1.5" stroke-linecap="round" class="steam-1"/>
    <path d="M306 201 q2 -4 -1 -7 q-2 -3 1 -6" fill="none" stroke="{p["steam"]}" stroke-width="1.5" stroke-linecap="round" class="steam-2"/>
    <path d="M310 201 q-1 -3 2 -6 q1 -3 -1 -5" fill="none" stroke="{p["steam"]}" stroke-width="1.2" stroke-linecap="round" class="steam-3"/>

    <!-- Desk Chair (subtle low silhouette so monitor shines) -->
    <rect x="434" y="280" width="8" height="24" fill="{p["desk_leg"]}"/>
    <rect x="410" y="302" width="56" height="5" rx="2.5" fill="{p["desk_leg"]}"/>
    <circle cx="412" cy="309" r="3" fill="{p["monitor_bezel"]}"/>
    <circle cx="438" cy="309" r="3" fill="{p["monitor_bezel"]}"/>
    <circle cx="464" cy="309" r="3" fill="{p["monitor_bezel"]}"/>
    <rect x="404" y="268" width="68" height="14" rx="4" fill="{p["chair"]}"/>
    <rect x="410" y="242" width="56" height="28" rx="6" fill="{p["chair"]}" stroke="{p["chair_hi"]}" stroke-width="1.5"/>
    <rect x="422" y="248" width="32" height="4" rx="2" fill="{p["accent"]}" opacity="0.32"/>

    <!-- Sleeping Cat on Cozy Cushion -->
    <ellipse cx="732" cy="304" rx="48" ry="12" fill="{p["cushion"]}"/>
    <ellipse cx="732" cy="301" rx="42" ry="9" fill="{p["chair_hi"]}" opacity="0.45"/>
    <!-- Tail -->
    <path d="M758 298 Q778 294 780 304 Q774 310 758 306" fill="{p["cat_dark"]}" class="cat-tail"/>
    <!-- Breathing body -->
    <g class="cat-breathe">
      <ellipse cx="730" cy="293" rx="28" ry="13" fill="{p["cat_main"]}"/>
      <ellipse cx="728" cy="296" rx="18" ry="7" fill="{p["cat_belly"]}" opacity="0.45"/>
      <!-- Stripes -->
      <path d="M724 282 v7 M732 281 v8 M740 282 v6" stroke="{p["cat_dark"]}" stroke-width="2.2" stroke-linecap="round"/>
      <!-- Head -->
      <circle cx="706" cy="292" r="10.5" fill="{p["cat_main"]}"/>
      <!-- Ears -->
      <polygon points="698,284 700,275 706,283" fill="{p["cat_main"]}"/>
      <polygon points="706,283 712,275 715,284" fill="{p["cat_main"]}"/>
      <!-- Closed sleeping eyes -->
      <path d="M700 293 q2.5 2 5 0 M708 293 q2.5 2 5 0" fill="none" stroke="#1e1510" stroke-width="1.3" stroke-linecap="round"/>
      <!-- Tiny nose -->
      <circle cx="706" cy="296" r="1.2" fill="#fb7185"/>
    </g>
    <!-- Floating Zzz -->
    <text x="708" y="272" font-family="{MONO_FONT}" font-size="9" font-weight="700" fill="{p["accent"]}" class="zzz-1">z</text>
    <text x="716" y="264" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{p["secondary"]}" class="zzz-2">Z</text>
    <text x="726" y="256" font-family="{MONO_FONT}" font-size="8" font-weight="700" fill="{p["accent"]}" class="zzz-3">z</text>

    <!-- Bottom HUD Strip -->
    <rect x="0" y="330" width="{WIDTH}" height="30" fill="{p["titlebar"]}"/>
    <line x1="0" y1="330" x2="{WIDTH}" y2="330" stroke="{p["border"]}" stroke-width="1"/>
    <circle cx="20" cy="345" r="4" fill="{p["accent"]}" class="blink-soft"/>
    <text x="32" y="349" font-family="{MONO_FONT}" font-size="11" fill="{p["text"]}">{esc(clamp_text(status_left, 82))}</text>
    <text x="{WIDTH - 18}" y="349" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{p["dim"]}">{esc(status_right)}</text>
  </g>

  <!-- Crisp outer bezel border -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{H - 1}" rx="16" fill="none" stroke="{p["border"]}" stroke-width="1"/>
</svg>
'''


def build_whoami_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    H = 198
    status = cfg.get("status_text", "BUILDING")
    display = cfg.get("display_name", cfg["username"])
    bio = cfg.get("bio", "")
    role = cfg.get("role", "Developer")
    loc = cfg.get("location", "")
    site_lbl = cfg.get("website_label") or cfg.get("website", "")
    tagline = cfg.get("tagline", "")

    lines = [
        ("whoami", f"{display} — {bio}" + (f" · {loc}" if loc else "")),
        ("role", role),
        ("building", f"HEMA_PORTFOLIO  ·  {site_lbl}"),
        ("mission", tagline),
    ]

    rows = []
    y = 76
    for idx, (cmd, val) in enumerate(lines):
        vcol = p["accent"] if idx == 0 else (p["secondary"] if idx == 1 else p["text"])
        rows.append(
            f'<text x="26" y="{y}" font-family="{MONO_FONT}" font-size="12.5" fill="{p["muted"]}">$</text>'
            f'<text x="42" y="{y}" font-family="{MONO_FONT}" font-size="12.5" font-weight="600" fill="{p["accent"]}">{esc(cmd)}</text>'
            f'<text x="132" y="{y}" font-family="{MONO_FONT}" font-size="12.5" fill="{p["dim"]}">→</text>'
            f'<text x="154" y="{y}" font-family="{MONO_FONT}" font-size="12.5" fill="{vcol}">{esc(clamp_text(val, 82))}</text>'
        )
        y += 26

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="WHOAMI terminal card for {esc(cfg["username"])}">
  <style>
    .cursor {{ animation: curBlink 1.1s steps(2, start) infinite; }}
    .dot-live {{ animation: pulse 2.2s ease-in-out infinite; }}
    @keyframes curBlink {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: 0; }} }}
    @keyframes pulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: .4; }} }}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{H - 1}" rx="14" fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1"/>
  <!-- Titlebar -->
  <path d="M1 14 Q1 1 14 1 H{WIDTH - 14} Q{WIDTH - 1} 1 {WIDTH - 1} 14 V40 H1 Z" fill="{p["titlebar"]}"/>
  <line x1="1" y1="40" x2="{WIDTH - 1}" y2="40" stroke="{p["border"]}" stroke-width="1"/>
  <circle cx="22" cy="20" r="5" fill="#fb7185"/>
  <circle cx="38" cy="20" r="5" fill="#fbbf24"/>
  <circle cx="54" cy="20" r="5" fill="#34d399"/>
  <text x="74" y="24" font-family="{MONO_FONT}" font-size="11.5" fill="{p["muted"]}">{esc(cfg["username"])}@github: ~/whoami</text>

  <!-- Right Status Pill -->
  <rect x="{WIDTH - 122}" y="9" width="102" height="22" rx="11" fill="{p["accent_soft"]}" stroke="{p["accent"]}" stroke-width="0.9" opacity="0.95"/>
  <circle cx="{WIDTH - 108}" cy="20" r="3.5" fill="{p["accent"]}" class="dot-live"/>
  <text x="{WIDTH - 98}" y="24" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{p["accent"]}">{esc(status[:10])}</text>

  <!-- Left accent rail -->
  <rect x="1" y="40" width="3" height="{H - 54}" fill="{p["accent"]}" opacity="0.75"/>

  <!-- Terminal Rows -->
  {"".join(rows)}

  <!-- Blinking prompt -->
  <text x="26" y="180" font-family="{MONO_FONT}" font-size="12.5" fill="{p["muted"]}">$</text>
  <rect x="42" y="168" width="9" height="14" rx="1.5" fill="{p["accent"]}" class="cursor"/>
  <text x="{WIDTH - 24}" y="180" text-anchor="end" font-family="{MONO_FONT}" font-size="10" fill="{p["dim"]}">&gt; WHOAMI · UTF-8</text>
</svg>
'''


def build_hud_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    H = 122
    st = cfg.get("stats", {})
    cards = [
        ("REPOSITORIES", str(st.get("repos", 0)), f'{st.get("followers", 0)} followers', p["accent"], "folder"),
        ("CONTRIBUTIONS", str(st.get("contributions", 0)), f'{st.get("commits", 0)} commits · {st.get("pull_requests", 0)} PRs', p["secondary"], "bolt"),
        ("TOTAL STARS", str(st.get("stars", 0)), "earned across repos", p["amber"], "star"),
        ("BEST STREAK", f'{st.get("best_streak", 0)}d', f'{st.get("current_streak", 0)}d current streak', p["violet"], "flame"),
    ]

    gap = 16
    cw = (WIDTH - gap * 3) / 4
    body = []

    def mini_icon(kind: str, x: float, y: float, col: str) -> str:
        if kind == "folder":
            return f'<path d="M{x} {y+2} h5 l2 2 h7 v9 h-14 z" fill="{col}" opacity="0.9"/>'
        if kind == "bolt":
            return f'<polygon points="{x+8},{y} {x+2},{y+7} {x+7},{y+7} {x+5},{y+14} {x+13},{y+6} {x+8},{y+6}" fill="{col}"/>'
        if kind == "star":
            return f'<polygon points="{x+7},{y} {x+9},{y+5} {x+14},{y+5} {x+10},{y+8} {x+12},{y+13} {x+7},{y+10} {x+2},{y+13} {x+4},{y+8} {x},{y+5} {x+5},{y+5}" fill="{col}"/>'
        return f'<path d="M{x+7} {y} q4 4 4 8 a4 4 0 0 1 -8 0 q0 -3 2 -5 q0 2 1 3 q0 -3 1 -6 z" fill="{col}"/>'

    for i, (label, val, sub, col, icon) in enumerate(cards):
        cx = i * (cw + gap)
        delay = f"{i * 0.4}s"
        body.append(
            f'<g>'
            f'<rect x="{cx + 0.5:.1f}" y="0.5" width="{cw - 1:.1f}" height="{H - 1}" rx="12" fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1"/>'
            f'<rect x="{cx + 18:.1f}" y="0.5" width="{cw - 36:.1f}" height="3" rx="1.5" fill="{col}" class="bar-glow" style="animation-delay:{delay}"/>'
            f'{mini_icon(icon, cx + cw - 34, 20, col)}'
            f'<text x="{cx + 20:.1f}" y="31" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.8" fill="{p["muted"]}">{esc(label)}</text>'
            f'<text x="{cx + 20:.1f}" y="76" font-family="{MONO_FONT}" font-size="34" font-weight="800" fill="{p["text"]}">{esc(val)}</text>'
            f'<text x="{cx + 20:.1f}" y="102" font-family="{MONO_FONT}" font-size="10.5" fill="{p["dim"]}">{esc(clamp_text(sub, 24))}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="GitHub HUD stats for {esc(cfg["username"])}">
  <style>
    .bar-glow {{ animation: barPulse 3.6s ease-in-out infinite; }}
    @keyframes barPulse {{ 0%,100% {{ opacity: .75; }} 50% {{ opacity: 1; }} }}
  </style>
  {"".join(body)}
</svg>
'''


def build_stack_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    H = 186
    langs = cfg.get("languages") or []
    total_pct = sum(max(0.0, float(x.get("pct", 0))) for x in langs) or 100.0
    bar_x = 24
    bar_w = WIDTH - 48
    bar_y = 52
    bar_h = 16

    # Segmented proportional bar clipped to rounded pill
    segments = []
    cur_x = float(bar_x)
    for i, lg in enumerate(langs[:6]):
        frac = max(0.0, float(lg.get("pct", 0))) / total_pct
        seg_w = (bar_w - (cur_x - bar_x)) if i == len(langs[:6]) - 1 else max(4.0, bar_w * frac)
        segments.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{lg["color"]}"/>'
        )
        cur_x += seg_w

    # 4-column language cards
    top_langs = langs[:4]
    lg_gap = 14
    lg_w = (WIDTH - 48 - lg_gap * 3) / 4
    lang_cards = []
    for i, lg in enumerate(top_langs):
        lx = 24 + i * (lg_w + lg_gap)
        pct_val = float(lg.get("pct", 0))
        pct_lbl = "<1%" if 0 < pct_val < 1 else f"{pct_val:.0f}%"
        fill_w = max(4.0, (lg_w - 28) * (pct_val / 100.0))
        lang_cards.append(
            f'<rect x="{lx:.1f}" y="84" width="{lg_w:.1f}" height="46" rx="8" fill="{p["card2"]}" stroke="{p["border"]}" stroke-width="0.9"/>'
            f'<rect x="{lx + 14:.1f}" y="98" width="9" height="9" rx="2.5" fill="{lg["color"]}"/>'
            f'<text x="{lx + 30:.1f}" y="106.5" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{p["text"]}">{esc(clamp_text(lg["name"], 11))}</text>'
            f'<text x="{lx + lg_w - 14:.1f}" y="106.5" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{p["muted"]}">{esc(pct_lbl)}</text>'
            f'<rect x="{lx + 14:.1f}" y="116" width="{lg_w - 28:.1f}" height="4" rx="2" fill="{p["border"]}" opacity="0.6"/>'
            f'<rect x="{lx + 14:.1f}" y="116" width="{fill_w:.1f}" height="4" rx="2" fill="{lg["color"]}"/>'
        )

    # Toolbox pills row
    toolbox = cfg.get("toolbox") or []
    pills = []
    px = 24.0
    for item in toolbox:
        label = str(item)
        pw = max(60.0, len(label) * 7.2 + 24)
        if px + pw > WIDTH - 24:
            break
        pills.append(
            f'<rect x="{px:.1f}" y="146" width="{pw:.1f}" height="24" rx="12" fill="{p["pill_bg"]}" stroke="{p["border"]}" stroke-width="0.9"/>'
            f'<text x="{px + pw/2:.1f}" y="162" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" fill="{p["text"]}">{esc(label)}</text>'
        )
        px += pw + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="Tech stack languages for {esc(cfg["username"])}">
  <defs>
    <clipPath id="stackBarClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8"/>
    </clipPath>
    <linearGradient id="shimmer" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    .shine {{ animation: slideShine 4.5s ease-in-out infinite; }}
    @keyframes slideShine {{ 0% {{ transform: translateX(-220px); }} 65%,100% {{ transform: translateX(920px); }} }}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{H - 1}" rx="14" fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1"/>
  <text x="24" y="32" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{p["accent"]}">&gt; TECH_STACK</text>
  <text x="{WIDTH - 24}" y="32" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{p["dim"]}">WEIGHTED BY REPO LANGUAGES</text>

  <!-- Segmented Language Bar -->
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8" fill="{p["card2"]}"/>
  <g clip-path="url(#stackBarClip)">
    {"".join(segments)}
    <rect x="0" y="{bar_y}" width="180" height="{bar_h}" fill="url(#shimmer)" class="shine"/>
  </g>

  {"".join(lang_cards)}
  {"".join(pills)}
</svg>
'''


def build_projects_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    projects = (cfg.get("featured_projects") or [])[:3]
    H = 192
    n = max(1, len(projects))
    gap = 16
    cw = (WIDTH - gap * (n - 1)) / n

    cards = []
    for i, proj in enumerate(projects):
        cx = i * (cw + gap)
        name = clamp_text(proj.get("name", "Project"), 20)
        tag = clamp_text(proj.get("tag", "REPO"), 12)
        desc_lines = wrap_lines(proj.get("description", ""), int((cw - 40) / 6.7), 2)
        lang = proj.get("language", "Code")
        lcol = proj.get("lang_color", p["accent"])
        stars = proj.get("stars", 0)
        forks = proj.get("forks", 0)
        tag_w = max(56.0, len(tag) * 6.5 + 18)

        cards.append(
            f'<g>'
            f'<rect x="{cx + 0.5:.1f}" y="36.5" width="{cw - 1:.1f}" height="{H - 37}" rx="12" fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1"/>'
            f'<rect x="{cx + 18:.1f}" y="36.5" width="{cw - 36:.1f}" height="3" rx="1.5" fill="{lcol}" opacity="0.9"/>'
            # Header tag
            f'<rect x="{cx + 18:.1f}" y="54" width="{tag_w:.1f}" height="19" rx="9.5" fill="{p["accent_soft"]}" stroke="{p["accent"]}" stroke-width="0.7" opacity="0.9"/>'
            f'<text x="{cx + 18 + tag_w/2:.1f}" y="67" text-anchor="middle" font-family="{MONO_FONT}" font-size="9" font-weight="700" fill="{p["accent"]}">{esc(tag)}</text>'
            # Arrow indicator
            f'<text x="{cx + cw - 20:.1f}" y="67" text-anchor="end" font-family="{MONO_FONT}" font-size="13" fill="{p["dim"]}">↗</text>'
            # Title
            f'<text x="{cx + 18:.1f}" y="99" font-family="{SANS_FONT}" font-size="16" font-weight="700" fill="{p["text"]}">{esc(name)}</text>'
            # Description
            f'<text x="{cx + 18:.1f}" y="122" font-family="{SANS_FONT}" font-size="11.5" fill="{p["muted"]}">{esc(desc_lines[0])}</text>'
            + (f'<text x="{cx + 18:.1f}" y="138" font-family="{SANS_FONT}" font-size="11.5" fill="{p["muted"]}">{esc(desc_lines[1])}</text>' if len(desc_lines) > 1 else "")
            # Divider + footer meta
            + f'<line x1="{cx + 18:.1f}" y1="156" x2="{cx + cw - 18:.1f}" y2="156" stroke="{p["border"]}" stroke-width="0.8"/>'
            f'<circle cx="{cx + 23:.1f}" cy="173" r="4.5" fill="{lcol}"/>'
            f'<text x="{cx + 34:.1f}" y="177" font-family="{MONO_FONT}" font-size="10.5" fill="{p["text"]}">{esc(lang)}</text>'
            f'<text x="{cx + cw - 18:.1f}" y="177" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{p["muted"]}">★ {stars}   ⑂ {forks}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="Featured projects for {esc(cfg["username"])}">
  <text x="4" y="20" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{p["accent"]}">&gt; FEATURED_PROJECTS</text>
  <text x="{WIDTH - 4}" y="20" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{p["dim"]}">AUTO-SYNCED FROM GITHUB &amp; PROFILE.JSON</text>
  {"".join(cards)}
</svg>
'''


def _preview_calendar(total: int, active_days: int, best_streak: int, current_streak: int) -> list[dict[str, Any]]:
    """
    Create a deterministic illustrative 52-week grid matching exact real totals
    (contributions=51, active_days=12, best_streak=3, current_streak=1) ONLY when
    no live GraphQL calendar has been synced yet.
    """
    days_count = 52 * 7
    grid = [0] * days_count
    # Distribute 12 active days in recent weeks ending with current_streak=1 and one run of best_streak=3
    active_offsets = [
        # (days ago from today)
        0,                  # current streak = 1 day
        9, 10, 11,          # best streak = 3 days
        18,
        29, 30,             # 2-day run
        46,
        68,
        95,
        124,
        158,
    ][: max(1, active_days)]
    weights = [4, 7, 5, 6, 4, 5, 3, 4, 4, 3, 3, 3]
    # Scale weights to sum exactly to `total`
    assigned = 0
    for idx, off in enumerate(active_offsets):
        pos = days_count - 1 - off
        if 0 <= pos < days_count:
            val = weights[idx % len(weights)]
            grid[pos] = val
            assigned += val
    # Fix any rounding diff on the peak day
    diff = total - assigned
    if diff != 0:
        peak = max(range(days_count), key=lambda k: grid[k])
        grid[peak] = max(1, grid[peak] + diff)

    today = dt.date.today()
    out = []
    for i in range(days_count):
        d = today - dt.timedelta(days=days_count - 1 - i)
        out.append({"date": d.isoformat(), "count": grid[i]})
    return out


def build_activity_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    H = 204
    st = cfg.get("stats", {})
    source = cfg.get("heatmap_source", "preview")
    cal = cfg.get("calendar_days") or []
    if len(cal) < 7 * 52:
        cal = _preview_calendar(
            int(st.get("contributions", 51)),
            int(st.get("active_days", 12)),
            int(st.get("best_streak", 3)),
            int(st.get("current_streak", 1)),
        )
        source = "preview"

    # Trim to last 364 days (52 weeks)
    cal = cal[-364:]
    cell = 11
    gap = 3.5
    step = cell + gap
    grid_w = 52 * step - gap
    gx = (WIDTH - grid_w) / 2 + 16  # room for Mon/Wed/Fri labels
    gy = 66

    # Month labels across the top
    months_seen: set[tuple[int, int]] = set()
    month_labels = []
    for w in range(52):
        idx = w * 7
        if idx < len(cal):
            d = dt.date.fromisoformat(cal[idx]["date"])
            key = (d.year, d.month)
            if key not in months_seen:
                months_seen.add(key)
                if w < 50:
                    month_labels.append(
                        f'<text x="{gx + w * step:.1f}" y="{gy - 10}" font-family="{MONO_FONT}" font-size="9.5" fill="{p["dim"]}">{d.strftime("%b")}</text>'
                    )

    # Day labels
    day_labels = [
        (1, "Mon"), (3, "Wed"), (5, "Fri")
    ]
    dl_svg = [
        f'<text x="{gx - 8:.1f}" y="{gy + r * step + 8.5:.1f}" text-anchor="end" font-family="{MONO_FONT}" font-size="9.5" fill="{p["dim"]}">{lbl}</text>'
        for r, lbl in day_labels
    ]

    # Cells
    max_c = max((int(d["count"]) for d in cal), default=1) or 1
    cells = []
    for idx, d in enumerate(cal):
        w = idx // 7
        r = idx % 7
        c = int(d["count"])
        if c <= 0:
            lvl = 0
        elif c <= max(1, max_c * 0.25):
            lvl = 1
        elif c <= max(2, max_c * 0.50):
            lvl = 2
        elif c <= max(3, max_c * 0.78):
            lvl = 3
        else:
            lvl = 4
        cx = gx + w * step
        cy = gy + r * step
        extra = ""
        if lvl == 4:
            extra = ' class="hot-cell"'
        cells.append(
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{p[f"hm{lvl}"]}"{extra}/>'
        )

    caption = (
        "Preview distribution matching real totals · GitHub Action syncs exact daily commits"
        if source == "preview"
        else f'Synced live from GitHub GraphQL · Last {len(cal)} days'
    )

    legend_x = WIDTH - 142
    legend_svg = [
        f'<text x="{legend_x - 8}" y="185" text-anchor="end" font-family="{MONO_FONT}" font-size="9.5" fill="{p["dim"]}">Less</text>'
    ]
    for i in range(5):
        legend_svg.append(
            f'<rect x="{legend_x + i * 15}" y="176" width="11" height="11" rx="2.5" fill="{p[f"hm{i}"]}"/>'
        )
    legend_svg.append(
        f'<text x="{legend_x + 5 * 15 + 4}" y="185" font-family="{MONO_FONT}" font-size="9.5" fill="{p["dim"]}">More</text>'
    )

    header_right = (
        f'{st.get("contributions", 0)} contribs  ·  '
        f'current {st.get("current_streak", 0)}d  ·  '
        f'best {st.get("best_streak", 0)}d'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="Contribution heatmap for {esc(cfg["username"])}">
  <style>
    .hot-cell {{ animation: cellPulse 3.2s ease-in-out infinite; }}
    @keyframes cellPulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: .72; }} }}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{H - 1}" rx="14" fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1"/>
  <text x="24" y="32" font-family="{MONO_FONT}" font-size="12.5" font-weight="700" fill="{p["accent"]}">&gt; CONTRIBUTION_LOG</text>
  <text x="{WIDTH - 24}" y="32" text-anchor="end" font-family="{MONO_FONT}" font-size="11" fill="{p["muted"]}">{esc(header_right)}</text>

  {"".join(month_labels)}
  {"".join(dl_svg)}
  {"".join(cells)}

  <text x="24" y="185" font-family="{MONO_FONT}" font-size="9.5" fill="{p["dim"]}">{esc(caption)}</text>
  {"".join(legend_svg)}
</svg>
'''


def build_footer_svg(cfg: dict[str, Any], mode: str) -> str:
    p = theme_palette(mode, cfg)
    H = 54
    now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="Profile footer for {esc(cfg["username"])}">
  <style>
    .pulse-dot {{ animation: footPulse 2.4s ease-in-out infinite; }}
    @keyframes footPulse {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: .3; }} }}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{H - 1}" rx="12" fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1"/>
  <circle cx="24" cy="27" r="4" fill="{p["accent"]}" class="pulse-dot"/>
  <text x="37" y="31" font-family="{MONO_FONT}" font-size="11" fill="{p["muted"]}">@{esc(cfg["username"])}  ·  100% self-hosted animated SVGs  ·  $0/mo</text>
  <text x="{WIDTH - 24}" y="31" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" fill="{p["dim"]}">UPDATED {now_str} · AUTO-SYNC VIA GITHUB ACTIONS</text>
</svg>
'''


def _http_json(url: str, headers: dict[str, str], payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, int]:
    """Return (current_streak, best_streak, active_days) from chronologically sorted days."""
    active = sum(1 for d in days if d["count"] > 0)
    best = 0
    run = 0
    for d in days:
        if d["count"] > 0:
            run += 1
            best = max(best, run)
        else:
            run = 0
    # Current streak (allow today to be 0 if yesterday was active)
    cur = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        cur += 1
        idx -= 1
    return cur, best, active


def fetch_github_data(cfg: dict[str, Any]) -> dict[str, Any]:
    """Refresh live stats, languages, repos, recent commits, and 52-week calendar via GitHub API."""
    username = cfg["username"]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{username}-profile-svg-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        user = _http_json(f"https://api.github.com/users/{username}", headers)
        repos = _http_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated",
            headers,
        )
    except urllib.error.URLError as exc:
        print(f"[warn] GitHub REST API unavailable ({exc}); keeping profile.json values.", file=sys.stderr)
        return cfg

    if user.get("name"):
        cfg["display_name"] = user["name"]
    if user.get("bio"):
        cfg["bio"] = user["bio"]
    if user.get("blog"):
        blog = user["blog"].strip()
        if blog and not blog.startswith("http"):
            blog = "https://" + blog
        cfg["website"] = blog
        cfg["website_label"] = blog.replace("https://", "").replace("http://", "").rstrip("/")
        cfg.setdefault("socials", {})["website"] = blog

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in own_repos)
    cfg.setdefault("stats", {})["repos"] = int(user.get("public_repos", len(own_repos)))
    cfg["stats"]["followers"] = int(user.get("followers", 0))
    cfg["stats"]["stars"] = total_stars

    # Aggregate language bytes
    lang_totals: dict[str, int] = {}
    lang_colors = {
        "JavaScript": "#f7df1e",
        "TypeScript": "#3178c6",
        "CSS": "#38bdf8",
        "HTML": "#e34c26",
        "Python": "#3572a5",
        "C++": "#f34b7d",
        "C": "#a8b9cc",
        "Java": "#b07219",
        "Rust": "#dea584",
        "Go": "#00add8",
        "Shell": "#89e051",
    }
    for r in own_repos[:15]:
        try:
            ldata = _http_json(r["languages_url"], headers)
            for k, v in ldata.items():
                lang_totals[k] = lang_totals.get(k, 0) + int(v)
        except Exception:
            pass
    if lang_totals:
        total_b = sum(lang_totals.values()) or 1
        top = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)[:4]
        cfg["languages"] = [
            {
                "name": k,
                "pct": round(v * 100.0 / total_b, 1),
                "color": lang_colors.get(k, "#34d399"),
            }
            for k, v in top
        ]

    # Top public repos for featured cards (keep custom cards if fewer than 3 repos exist)
    sorted_repos = sorted(
        own_repos,
        key=lambda r: (int(r.get("stargazers_count", 0)), r.get("pushed_at", "")),
        reverse=True,
    )
    if sorted_repos:
        auto_cards = []
        for r in sorted_repos[:3]:
            lang_name = r.get("language") or "Code"
            auto_cards.append(
                {
                    "name": r["name"],
                    "tag": "PROFILE" if r["name"] == username else "REPO",
                    "description": r.get("description") or f"Public {lang_name} repository by @{username}.",
                    "language": lang_name,
                    "lang_color": lang_colors.get(lang_name, "#34d399"),
                    "stars": int(r.get("stargazers_count", 0)),
                    "forks": int(r.get("forks_count", 0)),
                    "url": r.get("html_url", f"https://github.com/{username}"),
                }
            )
        # Preserve non-repo custom cards (like live showcase sites) if user has <3 repos
        if len(auto_cards) < 3:
            existing_names = {c["name"].lower() for c in auto_cards}
            for old in cfg.get("featured_projects", []):
                if old["name"].lower() not in existing_names and len(auto_cards) < 3:
                    auto_cards.append(old)
        cfg["featured_projects"] = auto_cards

    # Recent commit messages for the animated pixel monitor
    try:
        events = _http_json(f"https://api.github.com/users/{username}/events/public?per_page=30", headers)
        commit_lines = ["> git log --oneline (live)"]
        for ev in events:
            if ev.get("type") == "PushEvent":
                repo_short = ev.get("repo", {}).get("name", "").split("/")[-1]
                for c in ev.get("payload", {}).get("commits", []):
                    sha = (c.get("sha") or "")[:7]
                    msg = (c.get("message") or "").splitlines()[0]
                    commit_lines.append(f"{sha} {repo_short}: {msg}")
                    if len(commit_lines) >= 11:
                        break
            if len(commit_lines) >= 11:
                break
        if len(commit_lines) >= 4:
            commit_lines.append("> status: synced · online")
            cfg["monitor_lines"] = commit_lines
    except Exception:
        pass

    # GraphQL exact 52-week contribution calendar (requires GITHUB_TOKEN)
    if token:
        gql = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        try:
            gql_res = _http_json(
                "https://api.github.com/graphql",
                {**headers, "Content-Type": "application/json"},
                {"query": gql, "variables": {"login": username}},
            )
            cc = gql_res["data"]["user"]["contributionsCollection"]
            cal = cc["contributionCalendar"]
            days = [
                {"date": d["date"], "count": int(d["contributionCount"])}
                for w in cal["weeks"]
                for d in w["contributionDays"]
            ]
            days.sort(key=lambda x: x["date"])
            cur_s, best_s, act_d = compute_streaks(days)
            cfg["stats"]["contributions"] = int(cal["totalContributions"])
            cfg["stats"]["commits"] = int(cc["totalCommitContributions"])
            cfg["stats"]["pull_requests"] = int(cc["totalPullRequestContributions"])
            cfg["stats"]["current_streak"] = cur_s
            cfg["stats"]["best_streak"] = best_s
            cfg["stats"]["active_days"] = act_d
            cfg["calendar_days"] = days
            cfg["heatmap_source"] = "github-graphql"
        except Exception as exc:
            print(f"[warn] GraphQL fetch failed ({exc}); keeping previous heatmap.", file=sys.stderr)

    return cfg


def generate_all(cfg: dict[str, Any]) -> list[Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    builders = {
        "room": build_room_svg,
        "whoami": build_whoami_svg,
        "hud": build_hud_svg,
        "stack": build_stack_svg,
        "projects": build_projects_svg,
        "activity": build_activity_svg,
        "footer": build_footer_svg,
    }
    written: list[Path] = []
    for name, fn in builders.items():
        for mode in ("dark", "light"):
            out_path = ASSETS_DIR / f"{name}-{mode}.svg"
            out_path.write_text(fn(cfg, mode), encoding="utf-8")
            written.append(out_path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated GitHub Profile SVGs.")
    parser.add_argument("--fetch", action="store_true", help="Fetch live data from GitHub API before generating.")
    args = parser.parse_args()

    cfg = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    if args.fetch:
        cfg = fetch_github_data(cfg)
        PROFILE_PATH.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")

    written = generate_all(cfg)
    print(f"Generated {len(written)} animated SVG files in {ASSETS_DIR}")


if __name__ == "__main__":
    main()

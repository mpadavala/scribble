#!/usr/bin/env python3
"""Generate deep-dive topic summary PDFs — multi-page, dense, expert-level."""

import argparse
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path(__file__).parent / "output" / "deepdive"

# -- Fonts --
F_TITLE = "/System/Library/Fonts/MarkerFelt.ttc"
F_HEAD = "/System/Library/Fonts/MarkerFelt.ttc"
F_BODY = "/System/Library/Fonts/Supplemental/Chalkboard.ttc"
F_ACCENT = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"


def lf(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


# -- Colors --
BG = (252, 249, 241)
TITLE_C = (38, 40, 46)
SUB_C = (118, 112, 105)
BODY_C = (56, 54, 50)
DIV_C = (198, 192, 182)

SEC_COLORS = [
    ((58, 111, 104), (237, 246, 244)),    # teal
    ((176, 103, 95), (249, 238, 236)),    # red
    ((108, 140, 100), (240, 247, 238)),   # green
    ((122, 88, 128), (243, 237, 246)),    # purple
    ((82, 110, 148), (237, 242, 250)),    # blue
    ((166, 130, 58), (250, 246, 234)),    # gold
    ((148, 82, 110), (250, 237, 244)),    # pink
    ((88, 128, 108), (236, 246, 240)),    # sage
]

ACCENT_BGS = [
    (250, 243, 208), (248, 226, 222), (224, 240, 228),
    (230, 226, 244), (248, 236, 218), (232, 244, 248),
]

# -- Drawing helpers --

def wrap(text, font, maxw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        bbox = font.getbbox(t)
        if (bbox[2] - bbox[0]) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines or [""]


def draw_text_block(draw, text, x, y, font, color, maxw, line_spacing=10):
    lines = wrap(text, font, maxw)
    for line in lines:
        draw.text((x, y), line, fill=color, font=font)
        bbox = font.getbbox(line)
        y += (bbox[3] - bbox[1]) + line_spacing
    return y


def draw_rounded_rect(draw, xy, radius, fill=None, outline=None, width=1):
    x0, y0, x1, y1 = xy
    r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def section_header(draw, text, x, y, w, color_idx, font):
    fg, bg = SEC_COLORS[color_idx % len(SEC_COLORS)]
    draw_rounded_rect(draw, [x, y, x + w, y + 66], radius=8, fill=fg)
    draw.text((x + 16, y + 10), text.upper(), fill=(255, 255, 255), font=font)
    return y + 76


def render_deepdive(data):
    """Render deep-dive content as multi-page images, return list of PIL images."""
    W = 2480  # A4 portrait at 300 DPI
    H = 3508
    MARGIN = 100
    COL_W = (W - MARGIN * 3) // 2
    pages = []

    font_title = lf(F_TITLE, 120)
    font_subtitle = lf(F_ACCENT, 58)
    font_section = lf(F_HEAD, 54)
    font_head = lf(F_HEAD, 48)
    font_body = lf(F_BODY, 44)
    font_body_sm = lf(F_BODY, 42)
    font_bold = lf(F_HEAD, 44)
    font_q = lf(F_HEAD, 43)
    font_watermark = lf(F_BODY, 26)

    # ===================== PAGE 1 =====================
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Title bar
    draw_rounded_rect(draw, [0, 0, W, 8], radius=0, fill=SEC_COLORS[0][0])
    y = 40

    # Title
    title = data.get("title", "Deep Dive")
    title_lines = wrap(title, font_title, W - MARGIN * 2)
    for line in title_lines:
        bbox = font_title.getbbox(line)
        tw = bbox[2] - bbox[0]
        draw.text(((W - tw) // 2, y), line, fill=TITLE_C, font=font_title)
        y += (bbox[3] - bbox[1]) + 6
    y += 4

    # Subtitle
    subtitle = data.get("subtitle", "")
    if subtitle:
        sub_lines = wrap(subtitle, font_subtitle, W - MARGIN * 2)
        for line in sub_lines:
            bbox = font_subtitle.getbbox(line)
            tw = bbox[2] - bbox[0]
            draw.text(((W - tw) // 2, y), line, fill=SUB_C, font=font_subtitle)
            y += (bbox[3] - bbox[1]) + 4
    y += 10

    # Divider
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=DIV_C, width=2)
    y += 20

    # What Is It
    what = data.get("what_is_it", "")
    if what:
        draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + 4], radius=0, fill=SEC_COLORS[0][0])
        y += 12
        y = draw_text_block(draw, what, MARGIN + 10, y, font_body, BODY_C, W - MARGIN * 2 - 20)
        y += 16

    # ---- CORE CONCEPTS ----
    SECTION_GAP = 80
    ITEM_GAP = 30
    concepts = data.get("core_concepts", [])
    if concepts:
        y += SECTION_GAP
        y = section_header(draw, "Core Concepts", MARGIN, y, W - MARGIN * 2, 0, font_section)
        for i, item in enumerate(concepts):
            concept_name = item.get("concept", "")
            explanation = item.get("explanation", "")
            bg = ACCENT_BGS[i % len(ACCENT_BGS)]
            # Estimate height
            name_lines = wrap(concept_name, font_bold, W - MARGIN * 2 - 40)
            exp_lines = wrap(explanation, font_body_sm, W - MARGIN * 2 - 40)
            block_h = len(name_lines) * 54 + len(exp_lines) * 50 + 32

            if y + block_h > H - 80:
                _add_footer(draw, W, H, font_watermark)
                pages.append(img)
                img = Image.new("RGB", (W, H), BG)
                draw = ImageDraw.Draw(img)
                y = 60

            draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + block_h], radius=10, fill=bg)
            ty = y + 14
            for line in name_lines:
                draw.text((MARGIN + 16, ty), line, fill=SEC_COLORS[i % len(SEC_COLORS)][0], font=font_bold)
                ty += 54
            ty += 4
            for line in exp_lines:
                draw.text((MARGIN + 16, ty), line, fill=BODY_C, font=font_body_sm)
                ty += 50
            y += block_h + ITEM_GAP

    # ---- HOW IT WORKS ----
    steps = data.get("how_it_works", [])
    if steps:
        if y + SECTION_GAP + 80 + len(steps) * 56 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "How It Works", MARGIN, y, W - MARGIN * 2, 1, font_section)
        for i, step in enumerate(steps):
            fg = SEC_COLORS[1][0]
            # Number circle
            cx, cy = MARGIN + 24, y + 16
            draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=fg)
            num_bbox = font_bold.getbbox(str(i + 1))
            nw = num_bbox[2] - num_bbox[0]
            draw.text((cx - nw // 2, cy - 16), str(i + 1), fill=(255, 255, 255), font=font_bold)

            step_lines = wrap(step, font_body, W - MARGIN * 2 - 80)
            for line in step_lines:
                draw.text((MARGIN + 56, y), line, fill=BODY_C, font=font_body)
                y += 52
            y += ITEM_GAP

    # ---- TRADEOFFS ----
    tradeoffs = data.get("tradeoffs", [])
    if tradeoffs:
        needed = SECTION_GAP + 80 + len(tradeoffs) * 140
        if y + needed > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "Key Tradeoffs", MARGIN, y, W - MARGIN * 2, 2, font_section)
        for i, t in enumerate(tradeoffs):
            choice = t.get("choice", "")
            when_x = t.get("when_x", "")
            when_y = t.get("when_y", "")

            draw.text((MARGIN + 10, y), f"⚖  {choice}", fill=SEC_COLORS[2][0], font=font_bold)
            y += 50
            y = draw_text_block(draw, f"→ {when_x}", MARGIN + 30, y, font_body_sm, BODY_C, W - MARGIN * 2 - 50)
            y = draw_text_block(draw, f"→ {when_y}", MARGIN + 30, y, font_body_sm, BODY_C, W - MARGIN * 2 - 50)
            y += ITEM_GAP

    # ---- SCENARIOS ----
    scenarios = data.get("scenarios", [])
    if scenarios:
        needed = SECTION_GAP + 80 + len(scenarios) * 130
        if y + needed > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "Real-World Scenarios", MARGIN, y, W - MARGIN * 2, 3, font_section)
        for i, s in enumerate(scenarios):
            scenario = s.get("scenario", "")
            approach = s.get("approach", "")
            bg = ACCENT_BGS[i % len(ACCENT_BGS)]

            sc_lines = wrap(f"Q: {scenario}", font_q, W - MARGIN * 2 - 40)
            ap_lines = wrap(f"A: {approach}", font_body_sm, W - MARGIN * 2 - 40)
            block_h = len(sc_lines) * 52 + len(ap_lines) * 50 + 28

            if y + block_h > H - 80:
                _add_footer(draw, W, H, font_watermark)
                pages.append(img)
                img = Image.new("RGB", (W, H), BG)
                draw = ImageDraw.Draw(img)
                y = 60

            draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + block_h], radius=8, fill=bg)
            ty = y + 12
            for line in sc_lines:
                draw.text((MARGIN + 16, ty), line, fill=SEC_COLORS[3][0], font=font_q)
                ty += 52
            ty += 4
            for line in ap_lines:
                draw.text((MARGIN + 16, ty), line, fill=BODY_C, font=font_body_sm)
                ty += 50
            y += block_h + ITEM_GAP

    # Check if we need a new page for Q&A
    _add_footer(draw, W, H, font_watermark)
    pages.append(img)

    # ===================== PAGE 2: Q&A + Gotchas + Comparisons =====================
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    y = 50

    # ---- QUICK-FIRE Q&A ----
    qas = data.get("quick_fire", [])
    if qas:
        y += SECTION_GAP
        y = section_header(draw, "Quick-Fire Q&A", MARGIN, y, W - MARGIN * 2, 4, font_section)
        for i, qa in enumerate(qas):
            q = qa.get("q", "")
            a = qa.get("a", "")

            q_lines = wrap(f"Q: {q}", font_q, W - MARGIN * 2 - 30)
            a_lines = wrap(f"A: {a}", font_body_sm, W - MARGIN * 2 - 30)
            block_h = len(q_lines) * 52 + len(a_lines) * 50 + 24

            if y + block_h > H - 80:
                _add_footer(draw, W, H, font_watermark)
                pages.append(img)
                img = Image.new("RGB", (W, H), BG)
                draw = ImageDraw.Draw(img)
                y = 60

            # Alternating background
            if i % 2 == 0:
                draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + block_h], radius=6, fill=(245, 242, 235))

            ty = y + 10
            for line in q_lines:
                draw.text((MARGIN + 14, ty), line, fill=SEC_COLORS[4][0], font=font_q)
                ty += 52
            ty += 4
            for line in a_lines:
                draw.text((MARGIN + 14, ty), line, fill=BODY_C, font=font_body_sm)
                ty += 50
            y += block_h + ITEM_GAP

    # ---- GOTCHAS ----
    gotchas = data.get("gotchas", [])
    if gotchas:
        if y + SECTION_GAP + 80 + len(gotchas) * 60 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "Gotchas & Pitfalls", MARGIN, y, W - MARGIN * 2, 5, font_section)
        for i, gotcha in enumerate(gotchas):
            lines = wrap(f"⚠ {gotcha}", font_body, W - MARGIN * 2 - 30)
            for line in lines:
                if y > H - 80:
                    _add_footer(draw, W, H, font_watermark)
                    pages.append(img)
                    img = Image.new("RGB", (W, H), BG)
                    draw = ImageDraw.Draw(img)
                    y = 60
                draw.text((MARGIN + 10, y), line, fill=SEC_COLORS[1][0], font=font_body)
                y += 52
            y += ITEM_GAP

    # ---- COMPARISONS ----
    comparisons = data.get("comparisons", [])
    if comparisons:
        needed = SECTION_GAP + 80 + len(comparisons) * 85
        if y + needed > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "How It Compares", MARGIN, y, W - MARGIN * 2, 6, font_section)
        for i, comp in enumerate(comparisons):
            item = comp.get("item", "")
            diff = comp.get("difference", "")
            draw.text((MARGIN + 10, y), f"vs {item}:", fill=SEC_COLORS[6 % len(SEC_COLORS)][0], font=font_bold)
            y += 54
            lines = wrap(diff, font_body_sm, W - MARGIN * 2 - 40)
            for line in lines:
                draw.text((MARGIN + 30, y), line, fill=BODY_C, font=font_body_sm)
                y += 50
            y += ITEM_GAP

    # ---- ONE-LINERS ----
    one_liners = data.get("one_liners", [])
    if one_liners:
        needed = SECTION_GAP + 80 + len(one_liners) * 56
        if y + needed > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "One-Liner Summaries", MARGIN, y, W - MARGIN * 2, 0, font_section)
        for i, ol in enumerate(one_liners):
            term = ol.get("term", "")
            summary = ol.get("summary", "")
            text = f"{term}: {summary}"
            lines = wrap(text, font_body, W - MARGIN * 2 - 20)
            bg = ACCENT_BGS[i % len(ACCENT_BGS)]
            block_h = len(lines) * 52 + 16

            if y + block_h > H - 80:
                _add_footer(draw, W, H, font_watermark)
                pages.append(img)
                img = Image.new("RGB", (W, H), BG)
                draw = ImageDraw.Draw(img)
                y = 60

            draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + block_h], radius=6, fill=bg)
            ty = y + 7
            first = True
            for line in lines:
                if first:
                    # Bold the term part
                    colon_pos = line.find(":")
                    if colon_pos > 0:
                        draw.text((MARGIN + 10, ty), line[:colon_pos + 1], fill=SEC_COLORS[i % len(SEC_COLORS)][0], font=font_bold)
                        term_w = font_bold.getbbox(line[:colon_pos + 1])[2]
                        draw.text((MARGIN + 10 + term_w, ty), line[colon_pos + 1:], fill=BODY_C, font=font_body)
                    else:
                        draw.text((MARGIN + 10, ty), line, fill=BODY_C, font=font_body)
                    first = False
                else:
                    draw.text((MARGIN + 10, ty), line, fill=BODY_C, font=font_body)
                ty += 52
            y += block_h + ITEM_GAP

    # ---- RESOURCES ----
    resources = data.get("resources", [])
    if resources:
        if y + SECTION_GAP + 80 + len(resources) * 48 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y += SECTION_GAP
        y = section_header(draw, "Essential Resources", MARGIN, y, W - MARGIN * 2, 1, font_section)
        for res in resources:
            lines = wrap(f"📖  {res}", font_body, W - MARGIN * 2 - 20)
            for line in lines:
                draw.text((MARGIN + 10, y), line, fill=BODY_C, font=font_body)
                y += 46
            y += ITEM_GAP

    _add_footer(draw, W, H, font_watermark)
    pages.append(img)
    return pages


def _add_footer(draw, W, H, font):
    wm = f"Deep Dive — Generated {datetime.now().strftime('%Y-%m-%d')}"
    draw.text((W - 460, H - 40), wm, fill=SUB_C, font=font)
    # Color bar at bottom
    bar_w = W // len(SEC_COLORS)
    for i, (fg, _) in enumerate(SEC_COLORS):
        draw.rectangle([i * bar_w, H - 8, (i + 1) * bar_w, H], fill=fg)


def save_as_pdf(pages, outpath):
    if not pages:
        return
    rgb_pages = [p.convert("RGB") for p in pages]
    rgb_pages[0].save(
        str(outpath), "PDF", save_all=True,
        append_images=rgb_pages[1:] if len(rgb_pages) > 1 else [],
        resolution=300
    )


def main():
    parser = argparse.ArgumentParser(description="Generate deep-dive topic summary PDF")
    parser.add_argument("topic", help="Topic for the deep dive")
    parser.add_argument("--json-input", help="Use pre-generated JSON content")
    parser.add_argument("-o", "--output", help="Output filename")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(exist_ok=True)

    if args.json_input:
        with open(args.json_input) as f:
            data = json.load(f)
        print(f"Loaded content from {args.json_input}")
    else:
        print("Error: --json-input is required")
        sys.exit(1)

    slug = args.topic.lower().replace(" ", "-").replace(":", "").replace("/", "-")[:50]
    outname = args.output or f"{slug}-deepdive.pdf"
    outpath = OUTPUT_DIR / outname

    print("Rendering deep-dive PDF...")
    pages = render_deepdive(data)
    save_as_pdf(pages, outpath)
    print(f"Saved to: {outpath} ({len(pages)} pages)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate interview-ready story PDFs — 2-minute narratives with examples, insights, and stats."""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path(__file__).parent / "output" / "story"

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

# -- Spacing constants --
SECTION_GAP = 80
ITEM_GAP = 30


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


def _add_footer(draw, W, H, font):
    wm = f"Interview Story — Generated {datetime.now().strftime('%Y-%m-%d')}"
    draw.text((W - 520, H - 40), wm, fill=SUB_C, font=font)
    bar_w = W // len(SEC_COLORS)
    for i, (fg, _) in enumerate(SEC_COLORS):
        draw.rectangle([i * bar_w, H - 8, (i + 1) * bar_w, H], fill=fg)


def render_story(data):
    """Render story content as multi-page images, return list of PIL images."""
    W = 2480
    H = 3508
    MARGIN = 100
    pages = []

    font_title = lf(F_TITLE, 120)
    font_subtitle = lf(F_ACCENT, 58)
    font_section = lf(F_HEAD, 54)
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
    title = data.get("title", "Story")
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
    y += 30

    # ---- OPENER ----
    opener = data.get("opener", "")
    if opener:
        y = section_header(draw, "The Hook", MARGIN, y, W - MARGIN * 2, 0, font_section)
        draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + 4], radius=0, fill=SEC_COLORS[0][0])
        y += 12
        y = draw_text_block(draw, opener, MARGIN + 10, y, font_body, BODY_C, W - MARGIN * 2 - 20)
        y += ITEM_GAP

    # ---- CONTEXT ----
    context = data.get("context", "")
    if context:
        y += SECTION_GAP
        y = section_header(draw, "Why It Matters", MARGIN, y, W - MARGIN * 2, 4, font_section)
        y = draw_text_block(draw, context, MARGIN + 10, y, font_body, BODY_C, W - MARGIN * 2 - 20)
        y += ITEM_GAP

    # ---- CORE EXPLANATION ----
    core = data.get("core_explanation", "")
    if core:
        y += SECTION_GAP
        if y + 300 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y = section_header(draw, "Here's How It Works", MARGIN, y, W - MARGIN * 2, 2, font_section)
        y = draw_text_block(draw, core, MARGIN + 10, y, font_body, BODY_C, W - MARGIN * 2 - 20)
        y += ITEM_GAP

    # ---- REAL EXAMPLES ----
    examples = data.get("real_examples", [])
    if examples:
        y += SECTION_GAP
        if y + 200 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y = section_header(draw, "Real-World Examples", MARGIN, y, W - MARGIN * 2, 1, font_section)
        for i, ex in enumerate(examples):
            company = ex.get("company_or_case", "")
            what = ex.get("what_happened", "")
            bg = ACCENT_BGS[i % len(ACCENT_BGS)]

            name_lines = wrap(company, font_bold, W - MARGIN * 2 - 40)
            body_lines = wrap(what, font_body_sm, W - MARGIN * 2 - 40)
            block_h = len(name_lines) * 54 + len(body_lines) * 50 + 32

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
            for line in body_lines:
                draw.text((MARGIN + 16, ty), line, fill=BODY_C, font=font_body_sm)
                ty += 50
            y += block_h + ITEM_GAP

    # ---- KEY INSIGHTS ----
    insights = data.get("key_insights", [])
    if insights:
        y += SECTION_GAP
        if y + SECTION_GAP + 80 + len(insights) * 60 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y = section_header(draw, "Key Insights", MARGIN, y, W - MARGIN * 2, 3, font_section)
        for i, insight in enumerate(insights):
            lines = wrap(f"💡 {insight}", font_body, W - MARGIN * 2 - 30)
            for line in lines:
                if y > H - 80:
                    _add_footer(draw, W, H, font_watermark)
                    pages.append(img)
                    img = Image.new("RGB", (W, H), BG)
                    draw = ImageDraw.Draw(img)
                    y = 60
                draw.text((MARGIN + 10, y), line, fill=SEC_COLORS[3][0], font=font_body)
                y += 52
            y += ITEM_GAP

    # ---- STATS ----
    stats = data.get("stats", [])
    if stats:
        y += SECTION_GAP
        if y + SECTION_GAP + 80 + len(stats) * 80 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y = section_header(draw, "By The Numbers", MARGIN, y, W - MARGIN * 2, 5, font_section)
        for i, stat in enumerate(stats):
            value = stat.get("value", "")
            ctx = stat.get("context", "")
            bg = ACCENT_BGS[i % len(ACCENT_BGS)]

            val_lines = wrap(value, font_bold, W - MARGIN * 2 - 40)
            ctx_lines = wrap(ctx, font_body_sm, W - MARGIN * 2 - 40)
            block_h = len(val_lines) * 54 + len(ctx_lines) * 50 + 24

            if y + block_h > H - 80:
                _add_footer(draw, W, H, font_watermark)
                pages.append(img)
                img = Image.new("RGB", (W, H), BG)
                draw = ImageDraw.Draw(img)
                y = 60

            draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + block_h], radius=8, fill=bg)
            ty = y + 10
            for line in val_lines:
                draw.text((MARGIN + 16, ty), line, fill=SEC_COLORS[5][0], font=font_bold)
                ty += 54
            for line in ctx_lines:
                draw.text((MARGIN + 16, ty), line, fill=BODY_C, font=font_body_sm)
                ty += 50
            y += block_h + ITEM_GAP

    # ---- CLOSER ----
    closer = data.get("closer", "")
    if closer:
        y += SECTION_GAP
        if y + 250 > H - 80:
            _add_footer(draw, W, H, font_watermark)
            pages.append(img)
            img = Image.new("RGB", (W, H), BG)
            draw = ImageDraw.Draw(img)
            y = 60

        y = section_header(draw, "The Takeaway", MARGIN, y, W - MARGIN * 2, 6, font_section)
        draw_rounded_rect(draw, [MARGIN, y, W - MARGIN, y + 4], radius=0, fill=SEC_COLORS[6][0])
        y += 12
        y = draw_text_block(draw, closer, MARGIN + 10, y, font_body, BODY_C, W - MARGIN * 2 - 20)

    _add_footer(draw, W, H, font_watermark)
    pages.append(img)
    return pages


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
    parser = argparse.ArgumentParser(description="Generate interview story PDF")
    parser.add_argument("topic", help="Topic for the story")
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
    outname = args.output or f"{slug}-story.pdf"
    outpath = OUTPUT_DIR / outname

    print("Rendering story PDF...")
    pages = render_story(data)
    save_as_pdf(pages, outpath)
    print(f"Saved to: {outpath} ({len(pages)} pages)")


if __name__ == "__main__":
    main()

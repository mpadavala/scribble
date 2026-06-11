#!/usr/bin/env python3
"""Generate sketchnote-style mind map images from a topic using Claude API."""

import argparse
import json
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path(__file__).parent / "mindmaps"

# -- Fonts (macOS system fonts for sketchnote feel) --
F_TITLE = "/System/Library/Fonts/MarkerFelt.ttc"
F_NODE = "/System/Library/Fonts/MarkerFelt.ttc"
F_BODY = "/System/Library/Fonts/Supplemental/Chalkboard.ttc"
F_ACCENT = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"


def lf(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


# -- Colors --
BG = (252, 249, 241)
CENTER_BG = (58, 111, 104)
CENTER_FG = (255, 255, 255)
BRANCH_COLORS = [
    ((176, 103, 95), (249, 238, 236)),   # red
    ((58, 111, 104), (237, 246, 244)),    # teal
    ((108, 140, 100), (240, 247, 238)),   # green
    ((122, 88, 128), (243, 237, 246)),    # purple
    ((82, 110, 148), (237, 242, 250)),    # blue
    ((166, 130, 58), (250, 246, 234)),    # gold
    ((148, 82, 110), (250, 237, 244)),    # pink
    ((88, 128, 108), (236, 246, 240)),    # sage
]
LINE_C = (180, 174, 164)
BODY_C = (56, 54, 50)
SUB_C = (118, 112, 105)

# -- Icons (simple text-based) --
ICONS = {
    "brain": "⬢", "gear": "⚙", "lightbulb": "☆",
    "rocket": "⮚", "target": "◎", "book": "≡",
    "clock": "◴", "warning": "⚠", "star": "★",
    "check": "✔", "arrow_right": "➔",
}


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


def text_height(lines, font, spacing=4):
    h = 0
    for line in lines:
        bbox = font.getbbox(line)
        h += (bbox[3] - bbox[1]) + spacing
    return h


def draw_rounded_rect(draw, xy, radius, fill, outline=None, width=1):
    x0, y0, x1, y1 = xy
    r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def draw_curved_line(draw, start, end, color, width=3):
    sx, sy = start
    ex, ey = end
    mx = (sx + ex) / 2
    my = (sy + ey) / 2
    cx = mx + (ey - sy) * 0.15
    cy = my - (ex - sx) * 0.15
    steps = 30
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * sx + 2 * (1 - t) * t * cx + t ** 2 * ex
        y = (1 - t) ** 2 * sy + 2 * (1 - t) * t * cy + t ** 2 * ey
        pts.append((x, y))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=color, width=width)


def generate_mindmap_json(topic):
    """Call Claude API to generate mind map content."""
    try:
        import anthropic
    except ImportError:
        print("Error: anthropic package required. Run: pip install anthropic")
        sys.exit(1)

    client = anthropic.Anthropic()
    prompt = f"""Create a mind map structure for the topic: "{topic}"

Return a JSON object with this exact structure:
{{
    "center": "{topic}",
    "subtitle": "One-line description",
    "branches": [
        {{
            "label": "Branch Name (2-4 words)",
            "icon": "brain",
            "children": [
                "Child concept 1 (3-6 words)",
                "Child concept 2 (3-6 words)",
                "Child concept 3 (3-6 words)"
            ]
        }}
    ]
}}

Rules:
- Include exactly 6 branches
- Each branch has exactly 3 children
- Branch labels: 2-4 words max
- Children: 3-6 words each, concise and specific
- Available icons: brain, gear, lightbulb, rocket, target, book, clock, warning, star, check, arrow_right
- Pick icons that match each branch's concept
- Content should be accurate and insightful

Return ONLY the JSON, no markdown fences or explanation."""

    resp = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    text = resp.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def render_mindmap(data, width=3508, height=2480):
    """Render mind map as a landscape A4 image at 300 DPI."""
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    cx, cy = width // 2, height // 2

    font_title = lf(F_TITLE, 76)
    font_subtitle = lf(F_ACCENT, 40)
    font_branch = lf(F_NODE, 48)
    font_child = lf(F_BODY, 36)
    font_icon = lf(F_BODY, 52)
    font_watermark = lf(F_BODY, 22)

    # -- Draw decorative dots in background --
    import random
    random.seed(42)
    for _ in range(80):
        dx = random.randint(20, width - 20)
        dy = random.randint(20, height - 20)
        dist = math.sqrt((dx - cx) ** 2 + (dy - cy) ** 2)
        if dist > 300:
            r = random.randint(2, 5)
            alpha = random.randint(60, 120)
            draw.ellipse([dx - r, dy - r, dx + r, dy + r],
                         fill=(200, 194, 184, alpha))

    branches = data.get("branches", [])
    n = len(branches)

    # -- Compute branch positions in a radial layout --
    radius_branch = min(width, height) * 0.30
    branch_positions = []
    for i in range(n):
        angle = (2 * math.pi * i / n) - math.pi / 2
        bx = cx + radius_branch * math.cos(angle)
        by = cy + radius_branch * math.sin(angle)
        branch_positions.append((bx, by, angle))

    # -- Draw connections from center to branches (behind everything) --
    for bx, by, angle in branch_positions:
        draw_curved_line(draw, (cx, cy), (bx, by), LINE_C, width=3)

    # -- Draw child connections and child nodes --
    child_radius = min(width, height) * 0.19
    for i, (bx, by, angle) in enumerate(branch_positions):
        branch = branches[i] if i < len(branches) else {"label": "", "children": [], "icon": "star"}
        children = branch.get("children", [])
        color_fg, color_bg = BRANCH_COLORS[i % len(BRANCH_COLORS)]
        nc = len(children)

        for j, child_text in enumerate(children):
            spread = math.pi * 0.55
            if nc > 1:
                child_angle = angle - spread / 2 + (spread * j / (nc - 1))
            else:
                child_angle = angle

            child_x = bx + child_radius * math.cos(child_angle)
            child_y = by + child_radius * math.sin(child_angle)

            child_x = max(140, min(width - 140, child_x))
            child_y = max(80, min(height - 80, child_y))

            draw_curved_line(draw, (bx, by), (child_x, child_y), color_fg, width=2)

            child_lines = wrap(child_text, font_child, 280)
            th = text_height(child_lines, font_child)
            pad = 14
            box_w = 300
            box_h = th + pad * 2

            draw_rounded_rect(draw,
                              [child_x - box_w // 2, child_y - box_h // 2,
                               child_x + box_w // 2, child_y + box_h // 2],
                              radius=14, fill=color_bg, outline=color_fg, width=2)

            ty = child_y - box_h // 2 + pad
            for line in child_lines:
                bbox = font_child.getbbox(line)
                lw = bbox[2] - bbox[0]
                draw.text((child_x - lw // 2, ty), line, fill=BODY_C, font=font_child)
                ty += (bbox[3] - bbox[1]) + 4

    # -- Draw branch nodes --
    for i, (bx, by, angle) in enumerate(branch_positions):
        branch = branches[i] if i < len(branches) else {"label": "", "children": [], "icon": "star"}
        color_fg, color_bg = BRANCH_COLORS[i % len(BRANCH_COLORS)]
        label = branch.get("label", "")
        icon_key = branch.get("icon", "star")
        icon_char = ICONS.get(icon_key, "★")

        label_lines = wrap(label, font_branch, 220)
        th = text_height(label_lines, font_branch)
        pad = 18
        box_w = 260
        box_h = th + pad * 2 + 30  # extra for icon

        draw_rounded_rect(draw,
                          [bx - box_w // 2, by - box_h // 2,
                           bx + box_w // 2, by + box_h // 2],
                          radius=18, fill=color_fg, outline=None)

        icon_bbox = font_icon.getbbox(icon_char)
        iw = icon_bbox[2] - icon_bbox[0]
        draw.text((bx - iw // 2, by - box_h // 2 + pad - 4), icon_char,
                  fill=(255, 255, 255, 200), font=font_icon)

        ty = by - box_h // 2 + pad + 34
        for line in label_lines:
            bbox = font_branch.getbbox(line)
            lw = bbox[2] - bbox[0]
            draw.text((bx - lw // 2, ty), line, fill=(255, 255, 255), font=font_branch)
            ty += (bbox[3] - bbox[1]) + 4

    # -- Draw center node --
    center_r = 160
    draw.ellipse([cx - center_r - 8, cy - center_r - 8,
                  cx + center_r + 8, cy + center_r + 8],
                 fill=(48, 96, 90))
    draw.ellipse([cx - center_r, cy - center_r,
                  cx + center_r, cy + center_r],
                 fill=CENTER_BG)

    title = data.get("center", "Topic")
    title_lines = wrap(title, font_title, center_r * 2 - 30)
    th = text_height(title_lines, font_title, spacing=6)
    subtitle = data.get("subtitle", "")
    sub_lines = wrap(subtitle, font_subtitle, center_r * 2 - 20)
    sub_h = text_height(sub_lines, font_subtitle, spacing=4) if subtitle else 0
    total_h = th + sub_h + (10 if subtitle else 0)

    ty = cy - total_h // 2
    for line in title_lines:
        bbox = font_title.getbbox(line)
        lw = bbox[2] - bbox[0]
        draw.text((cx - lw // 2, ty), line, fill=CENTER_FG, font=font_title)
        ty += (bbox[3] - bbox[1]) + 6

    if subtitle:
        ty += 6
        for line in sub_lines:
            bbox = font_subtitle.getbbox(line)
            lw = bbox[2] - bbox[0]
            draw.text((cx - lw // 2, ty), line, fill=(220, 230, 225), font=font_subtitle)
            ty += (bbox[3] - bbox[1]) + 4

    # -- Watermark --
    from datetime import datetime
    wm = f"Generated {datetime.now().strftime('%Y-%m-%d')}"
    draw.text((width - 320, height - 40), wm, fill=SUB_C, font=font_watermark)

    return img


def main():
    parser = argparse.ArgumentParser(description="Generate a sketchnote mind map")
    parser.add_argument("topic", help="Topic for the mind map")
    parser.add_argument("--json-input", help="Use pre-generated JSON instead of calling Claude API")
    parser.add_argument("-o", "--output", help="Output filename (default: topic-slug-mindmap.png)")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(exist_ok=True)

    if args.json_input:
        with open(args.json_input) as f:
            data = json.load(f)
        print(f"Loaded content from {args.json_input}")
    else:
        print(f"Generating mind map content for: {args.topic}")
        data = generate_mindmap_json(args.topic)

    slug = args.topic.lower().replace(" ", "-").replace(":", "").replace("/", "-")[:50]
    outname = args.output or f"{slug}-mindmap.png"
    outpath = OUTPUT_DIR / outname

    print("Rendering mind map...")
    img = render_mindmap(data)
    img.save(str(outpath), "PNG", quality=95)
    print(f"Saved to: {outpath}")


if __name__ == "__main__":
    main()

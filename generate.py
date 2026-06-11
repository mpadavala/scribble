#!/usr/bin/env python3
"""Generate dense sketchnote-style one-pager PDFs with 15+ visual areas."""

import argparse
import json
import math
import os
import random
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAMPLES_DIR = Path(__file__).parent / "samples"
OUTPUT_DIR = Path(__file__).parent / "output" / "onepager"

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

SEC_C = [(58, 111, 104), (176, 103, 95), (108, 140, 100), (122, 88, 128), (82, 110, 148), (166, 130, 58)]
BOX_F = [(237, 246, 244), (249, 238, 236), (240, 247, 238), (243, 237, 246), (237, 242, 250), (250, 246, 234)]
HIGHLIGHTS = [(250, 243, 208), (248, 226, 222), (224, 240, 228), (230, 226, 244), (248, 236, 218)]

# -- Drawing helpers --

def wrap(text, font, maxw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        if font.getbbox(t)[2] - font.getbbox(t)[0] > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def rr(d, xy, r, fill=None, outline=None, w=2):
    x1,y1,x2,y2 = xy; r = min(r,(x2-x1)//2,(y2-y1)//2)
    if fill:
        d.rectangle([x1+r,y1,x2-r,y2], fill=fill); d.rectangle([x1,y1+r,x2,y2-r], fill=fill)
        for cx,cy,a0,a1 in [(x1,y1,180,270),(x2-2*r,y1,270,360),(x1,y2-2*r,90,180),(x2-2*r,y2-2*r,0,90)]:
            d.pieslice([cx,cy,cx+2*r,cy+2*r], a0, a1, fill=fill)
    if outline:
        for cx,cy,a0,a1 in [(x1,y1,180,270),(x2-2*r,y1,270,360),(x1,y2-2*r,90,180),(x2-2*r,y2-2*r,0,90)]:
            d.arc([cx,cy,cx+2*r,cy+2*r], a0, a1, fill=outline, width=w)
        d.line([(x1+r,y1),(x2-r,y1)],fill=outline,width=w); d.line([(x1+r,y2),(x2-r,y2)],fill=outline,width=w)
        d.line([(x1,y1+r),(x1,y2-r)],fill=outline,width=w); d.line([(x2,y1+r),(x2,y2-r)],fill=outline,width=w)

def wavy(d, x1, x2, y, c, w=2, amp=3, freq=0.15):
    pts = [(x, y + math.sin(x*freq)*amp) for x in range(int(x1), int(x2), 3)]
    if len(pts)>1: d.line(pts, fill=c, width=w)

def arrow_head(d, end, dx, dy, c, sz=10):
    l = math.sqrt(dx*dx+dy*dy)
    if l==0: return
    ux,uy = dx/l, dy/l
    bx,by = end[0]-ux*sz, end[1]-uy*sz
    d.polygon([end, (bx+uy*sz*0.5,by-ux*sz*0.5), (bx-uy*sz*0.5,by+ux*sz*0.5)], fill=c)

def draw_star(d, cx, cy, sz, c):
    pts = []
    for i in range(10):
        a = math.pi/2 + i*math.pi/5
        r = sz if i%2==0 else sz*0.4
        pts.append((cx+r*math.cos(a), cy-r*math.sin(a)))
    d.polygon(pts, fill=c)

# -- Icon drawing --

def icon_lightbulb(d, cx, cy, sz, c):
    r = sz*0.35
    d.ellipse([cx-r, cy-r-sz*0.08, cx+r, cy+r-sz*0.08], outline=c, width=2)
    d.rectangle([cx-r*0.35, cy+r-sz*0.05, cx+r*0.35, cy+r+sz*0.12], outline=c, width=2)
    for a in [30,60,90,120,150]:
        rad=math.radians(a); d.line([(cx+(r+3)*math.cos(rad), cy-sz*0.08-(r+3)*math.sin(rad)),
            (cx+(r+sz*0.18)*math.cos(rad), cy-sz*0.08-(r+sz*0.18)*math.sin(rad))], fill=c, width=2)

def icon_gear(d, cx, cy, sz, c):
    r1,r2 = sz*0.3, sz*0.45
    d.ellipse([cx-r1,cy-r1,cx+r1,cy+r1], outline=c, width=2)
    for i in range(8):
        a=i*math.pi/4; d.line([(cx+r1*math.cos(a),cy+r1*math.sin(a)),
            (cx+r2*math.cos(a),cy+r2*math.sin(a))], fill=c, width=3)

def icon_arrow(d, cx, cy, sz, c):
    d.line([(cx-sz*0.4,cy),(cx+sz*0.3,cy)], fill=c, width=2)
    arrow_head(d, (cx+sz*0.4,cy), sz, 0, c, sz*0.25)

def icon_clock(d, cx, cy, sz, c):
    r=sz*0.38; d.ellipse([cx-r,cy-r,cx+r,cy+r], outline=c, width=2)
    d.line([(cx,cy),(cx,cy-r*0.7)], fill=c, width=2)
    d.line([(cx,cy),(cx+r*0.5,cy+r*0.2)], fill=c, width=2)

def icon_book(d, cx, cy, sz, c):
    w,h=sz*0.5,sz*0.4; d.rectangle([cx-w,cy-h,cx+w,cy+h], outline=c, width=2)
    d.line([(cx,cy-h),(cx,cy+h)], fill=c, width=2)

def icon_check(d, cx, cy, sz, c):
    d.line([(cx-sz*0.25,cy),(cx-sz*0.05,cy+sz*0.25),(cx+sz*0.3,cy-sz*0.2)], fill=c, width=3)

def icon_warning(d, cx, cy, sz, c):
    r=sz*0.4; d.polygon([(cx,cy-r),(cx-r,cy+r*0.7),(cx+r,cy+r*0.7)], outline=c, width=2)
    d.line([(cx,cy-r*0.2),(cx,cy+r*0.2)], fill=c, width=2)
    d.ellipse([cx-2,cy+r*0.35,cx+2,cy+r*0.45], fill=c)

def icon_brain(d, cx, cy, sz, c):
    r=sz*0.35
    d.arc([cx-r,cy-r,cx+r,cy+r], 200, 340, fill=c, width=2)
    d.arc([cx-r*0.8,cy-r*0.6,cx+r*0.6,cy+r*0.8], 20, 160, fill=c, width=2)
    d.arc([cx-r*0.4,cy-r*0.9,cx+r*0.9,cy+r*0.3], 250, 80, fill=c, width=2)

def icon_target(d, cx, cy, sz, c):
    for i in range(3):
        r=sz*(0.15+i*0.12); d.ellipse([cx-r,cy-r,cx+r,cy+r], outline=c, width=2)

def icon_rocket(d, cx, cy, sz, c):
    d.polygon([(cx,cy-sz*0.4),(cx-sz*0.15,cy+sz*0.2),(cx+sz*0.15,cy+sz*0.2)], outline=c, width=2)
    d.line([(cx-sz*0.15,cy+sz*0.2),(cx-sz*0.25,cy+sz*0.35)], fill=c, width=2)
    d.line([(cx+sz*0.15,cy+sz*0.2),(cx+sz*0.25,cy+sz*0.35)], fill=c, width=2)

ICONS = {"lightbulb": icon_lightbulb, "gear": icon_gear, "arrow_right": icon_arrow,
         "clock": icon_clock, "book": icon_book, "check": icon_check, "warning": icon_warning,
         "brain": icon_brain, "target": icon_target, "rocket": icon_rocket, "star": lambda d,cx,cy,sz,c: draw_star(d,cx,cy,sz*0.35,c)}

def draw_icon(d, name, cx, cy, sz, c):
    fn = ICONS.get(name)
    if fn: fn(d, cx, cy, sz, c)

# -- A4 300 DPI --
PW, PH = 2480, 3508
MG = 80
COL3_W = (PW - 2*MG - 2*30) // 3  # ~760
COL2_W = (PW - 2*MG - 30) // 2    # ~1170
GAP = 30
PAD = 22

# -- Renderer --

def render(content, output_path):
    img = Image.new("RGB", (PW, PH * 2), BG)
    d = ImageDraw.Draw(img)
    rng = random.Random(42)

    ft = lf(F_TITLE, 120); fh = lf(F_HEAD, 52); fb = lf(F_BODY, 36)
    fs = lf(F_BODY, 30); fa = lf(F_ACCENT, 34); fk = lf(F_HEAD, 40)
    fl = lf(F_ACCENT, 28); fx = lf(F_BODY, 26)

    hlh, blh, slh = 60, 44, 38  # heading, body, small line heights

    y = MG
    uw = PW - 2*MG

    # === TOP COLOR BAR ===
    sw = uw // len(SEC_C)
    for i,c in enumerate(SEC_C):
        d.rectangle([MG+i*sw, y, MG+(i+1)*sw, y+10], fill=c)
    y += 22

    # === TITLE ===
    title = content["title"].upper()
    tb = ft.getbbox(title); tw = tb[2]-tb[0]; th = tb[3]-tb[1]
    tx = (PW-tw)//2
    d.rectangle([tx-12, y-4, tx+tw+12, y+th+8], fill=(255,243,200))
    d.text((tx,y), title, fill=TITLE_C, font=ft)
    y += th+8
    wavy(d, tx-5, tx+tw+5, y, SEC_C[0], 3, 5, 0.1)
    y += 16

    # Subtitle
    sub = content.get("subtitle","")
    if sub:
        sl = wrap(sub, fa, uw-40)
        for ln in sl:
            sb = fa.getbbox(ln); sw2 = sb[2]-sb[0]
            d.text(((PW-sw2)//2, y), ln, fill=SUB_C, font=fa)
            y += 36
        y += 6

    # Divider
    for x in range(MG+10, PW-MG-10, 14):
        d.line([(x,y),(x+7,y)], fill=DIV_C, width=2)
    y += 24

    blocks = content.get("blocks", [])
    facts = content.get("facts", [])
    keywords = content.get("keywords", [])
    flow = content.get("flow")
    tips = content.get("tips", [])
    cheatsheet = content.get("cheatsheet", [])
    memory = content.get("memory_hook", "")

    # === LAYOUT ZONES ===
    # Zone 1: 2 concept blocks + sidebar (facts + keywords)
    zone_top = y
    sidebar_w = COL3_W
    main_w = PW - 2*MG - sidebar_w - GAP

    # -- Draw first 2 concept blocks (left, stacked) --
    def draw_block(bx, by, bw, sec, idx, icon_name=None):
        c = SEC_C[idx % len(SEC_C)]; f = BOX_F[idx % len(BOX_F)]
        hl = wrap(sec["heading"].upper(), fh, bw-2*PAD)
        bl = wrap(sec["body"], fb, bw-2*PAD-(50 if icon_name else 0))
        h = PAD + len(hl)*hlh + 12 + len(bl)*blh + PAD
        rr(d, (bx,by,bx+bw,by+h), 14, fill=f, outline=c, w=2)
        tx2, ty = bx+PAD, by+PAD
        for ln in hl:
            d.text((tx2,ty), ln, fill=c, font=fh); ty += hlh
        wavy(d, tx2, tx2+min(fh.getbbox(hl[0])[2]-fh.getbbox(hl[0])[0]+10, bw-2*PAD) if hl else tx2+50, ty-6, c, 2, 2, 0.2)
        ty += 10
        if icon_name:
            draw_icon(d, icon_name, bx+bw-PAD-25, by+PAD+25, 50, c)
        for ln in bl:
            d.text((tx2,ty), ln, fill=BODY_C, font=fb); ty += blh
        return h

    cy1 = zone_top
    for i in range(min(2, len(blocks))):
        h = draw_block(MG, cy1, main_w, blocks[i], i, blocks[i].get("icon"))
        cy1 += h + GAP//2

    # -- Stat boxes in left-side gap (mixed: squares + rectangles) --
    stats = content.get("stats", [])
    if stats:
        n_stats = min(len(stats), 6)
        stat_gap = 12
        stat_h = 95
        cy1 += 10

        # Row 1: [narrow] [narrow] [wide] — fills exact main_w
        # Row 2: [wide] [narrow] [narrow] — mirror pattern
        narrow = (main_w - 2 * stat_gap) * 3 // 10
        wide = main_w - 2 * narrow - 2 * stat_gap

        row_patterns = [
            [(0, narrow), (narrow + stat_gap, narrow), (2 * narrow + 2 * stat_gap, wide)],
            [(0, wide), (wide + stat_gap, narrow), (wide + narrow + 2 * stat_gap, narrow)],
        ]

        idx = 0
        for row_i, pattern in enumerate(row_patterns):
            if idx >= n_stats:
                break
            sy_stat = cy1 + row_i * (stat_h + stat_gap)
            for x_off, bw in pattern:
                if idx >= n_stats:
                    break
                sx_stat = MG + x_off
                sc = SEC_C[idx % len(SEC_C)]
                bg = BOX_F[idx % len(BOX_F)]

                rr(d, (sx_stat, sy_stat, sx_stat + bw, sy_stat + stat_h), 12, fill=bg, outline=sc, w=2)

                stat_entry = stats[idx]
                val = stat_entry.get("value", "")
                label = stat_entry.get("label", "")

                font_val = lf(F_HEAD, 36)
                vb = font_val.getbbox(val)
                vw = vb[2] - vb[0]
                d.text((sx_stat + (bw - vw) // 2, sy_stat + 10), val, fill=sc, font=font_val)

                ll = wrap(label, fx, bw - 14)
                ty_s = sy_stat + 52
                for ln in ll:
                    lb = fx.getbbox(ln); lw = lb[2] - lb[0]
                    d.text((sx_stat + (bw - lw) // 2, ty_s), ln, fill=BODY_C, font=fx)
                    ty_s += 26
                idx += 1

        total_rows = min(2, (n_stats + 2) // 3)
        cy1 += total_rows * (stat_h + stat_gap) + 8

    # -- Keywords moved to left side below stats to fill gap --
    if keywords:
        cy1 += 6
        rr(d, (MG, cy1, MG+main_w, cy1+34), 8, fill=SEC_C[3], outline=SEC_C[3])
        d.text((MG+10, cy1+4), "KEY TERMS", fill=(255,255,255), font=fk)
        cy1 += 42
        for i, kw in enumerate(keywords):
            fl2 = wrap(f"{kw['definition']}", fs, main_w-2*PAD)
            h = 36 + len(fl2)*slh + 12
            rr(d, (MG, cy1, MG+main_w, cy1+h), 10, fill=BOX_F[(i+3)%len(BOX_F)], outline=SEC_C[(i+3)%len(SEC_C)], w=2)
            d.text((MG+PAD, cy1+6), kw["term"].upper(), fill=SEC_C[(i+3)%len(SEC_C)], font=fk)
            ty2 = cy1+40
            for ln in fl2:
                d.text((MG+PAD, ty2), ln, fill=BODY_C, font=fs); ty2 += slh
            cy1 += h + 8

    # -- Sidebar: Facts --
    sx = MG + main_w + GAP
    sy = zone_top
    if facts:
        rr(d, (sx, sy, sx+sidebar_w, sy+34), 8, fill=SEC_C[4], outline=SEC_C[4])
        d.text((sx+10, sy+4), "QUICK FACTS", fill=(255,255,255), font=fk)
        sy += 42
        for i, fact in enumerate(facts):
            fc = HIGHLIGHTS[i % len(HIGHLIGHTS)]
            fl2 = wrap(fact, fs, sidebar_w-2*PAD-10)
            h = len(fl2)*slh + 16
            rr(d, (sx, sy, sx+sidebar_w, sy+h), 10, fill=fc)
            draw_star(d, sx+16, sy+h//2, 8, SEC_C[i%len(SEC_C)])
            ty2 = sy+8
            for ln in fl2:
                d.text((sx+PAD+10, ty2), ln, fill=BODY_C, font=fs); ty2 += slh
            sy += h + 8

    # -- Sidebar: Highlights (fills remaining right-side gap to match left) --
    highlights = content.get("highlights", [])
    if highlights:
        sy += 10
        rr(d, (sx, sy, sx+sidebar_w, sy+34), 8, fill=SEC_C[2], outline=SEC_C[2])
        d.text((sx+10, sy+4), "DID YOU KNOW?", fill=(255,255,255), font=fk)
        sy += 42
        for i, hl_text in enumerate(highlights):
            sc = SEC_C[(i+2) % len(SEC_C)]
            fl2 = wrap(hl_text, fs, sidebar_w-2*PAD-10)
            h = len(fl2)*slh + 16
            rr(d, (sx, sy, sx+sidebar_w, sy+h), 10, fill=BOX_F[(i+2)%len(BOX_F)], outline=sc, w=2)
            icon_lightbulb(d, sx+16, sy+h//2, 20, sc)
            ty2 = sy+8
            for ln in fl2:
                d.text((sx+PAD+14, ty2), ln, fill=BODY_C, font=fs); ty2 += slh
            sy += h + 8

    zone1_bottom = max(cy1, sy) + 10

    # === Zone 2: Flow diagram (full width) ===
    fy = zone1_bottom
    if flow:
        steps = flow.get("steps", [])
        ftitle = flow.get("title", "Process")
        flow_h = 180
        rr(d, (MG, fy, PW-MG, fy+flow_h), 14, fill=(235,245,255), outline=SEC_C[4], w=2)
        d.text((MG+PAD, fy+10), ftitle.upper(), fill=SEC_C[4], font=fh)
        wavy(d, MG+PAD, MG+PAD+fh.getbbox(ftitle.upper())[2], fy+55, SEC_C[4], 2, 2, 0.2)

        n = len(steps)
        if n > 0:
            step_w = (uw - 2*PAD - (n-1)*60) // n
            step_y = fy + 70
            for i, step in enumerate(steps):
                step_x = MG + PAD + i*(step_w + 60)
                sc = SEC_C[i % len(SEC_C)]
                rr(d, (step_x, step_y, step_x+step_w, step_y+80), 12, fill=BOX_F[i%len(BOX_F)], outline=sc, w=2)
                sl2 = wrap(step, fs, step_w-16)
                ty2 = step_y + 8 + (80 - len(sl2)*slh)//2
                for ln in sl2:
                    d.text((step_x+8, ty2), ln, fill=sc, font=fs); ty2 += slh
                if i < n-1:
                    ax1 = step_x+step_w+5; ax2 = step_x+step_w+55
                    ay = step_y+40
                    d.line([(ax1,ay),(ax2-10,ay)], fill=sc, width=3)
                    arrow_head(d, (ax2-5,ay), 1, 0, sc, 12)
        fy += flow_h + GAP//2

    # === Zone 3: Next concept blocks (2 cols) ===
    remaining_blocks = blocks[2:]
    mid_w = COL2_W
    cy_left = fy
    cy_right = fy
    for i, blk in enumerate(remaining_blocks):
        if i % 2 == 0:
            h = draw_block(MG, cy_left, mid_w, blk, i+2, blk.get("icon"))
            cy_left += h + GAP//2
        else:
            h = draw_block(MG+mid_w+GAP, cy_right, PW-2*MG-mid_w-GAP, blk, i+2, blk.get("icon"))
            cy_right += h + GAP//2

    zone3_bottom = max(cy_left, cy_right) + 10

    # === Zone 4: Cheatsheet + Tips side by side ===
    z4y = zone3_bottom
    cs_w = COL2_W
    tip_w = PW - 2*MG - cs_w - GAP

    # Cheatsheet
    if cheatsheet:
        rr(d, (MG, z4y, MG+cs_w, z4y+34), 8, fill=SEC_C[1], outline=SEC_C[1])
        icon_book(d, MG+cs_w-30, z4y+17, 30, (255,255,255))
        d.text((MG+10, z4y+3), "CHEAT SHEET", fill=(255,255,255), font=fk)
        csy = z4y + 42
        for i, item in enumerate(cheatsheet):
            il = wrap(item, fs, cs_w-2*PAD-30)
            h = len(il)*slh + 14
            hc = HIGHLIGHTS[i % len(HIGHLIGHTS)]
            d.rectangle([MG+PAD, csy, MG+cs_w-PAD, csy+h], fill=hc)
            icon_check(d, MG+PAD+12, csy+h//2, 22, SEC_C[2])
            ty2 = csy+7
            for ln in il:
                d.text((MG+PAD+28, ty2), ln, fill=BODY_C, font=fs); ty2 += slh
            csy += h + 6
        cs_bottom = csy + 10

    # Tips
    if tips:
        tip_x = MG + cs_w + GAP
        rr(d, (tip_x, z4y, tip_x+tip_w, z4y+34), 8, fill=SEC_C[0], outline=SEC_C[0])
        icon_lightbulb(d, tip_x+tip_w-30, z4y+17, 28, (255,255,255))
        d.text((tip_x+10, z4y+3), "TIPS & INSIGHTS", fill=(255,255,255), font=fk)
        tsy = z4y + 42
        for i, tip in enumerate(tips):
            tl = wrap(tip, fs, tip_w-2*PAD-30)
            h = len(tl)*slh + 14
            rr(d, (tip_x, tsy, tip_x+tip_w, tsy+h), 10, fill=BOX_F[i%len(BOX_F)], outline=SEC_C[i%len(SEC_C)], w=2)
            icon_lightbulb(d, tip_x+PAD+10, tsy+h//2, 22, SEC_C[i%len(SEC_C)])
            ty2 = tsy+7
            for ln in tl:
                d.text((tip_x+PAD+28, ty2), ln, fill=BODY_C, font=fs); ty2 += slh
            tsy += h + 8
        tip_bottom = tsy + 10

    z4_bottom = max(cs_bottom if cheatsheet else z4y, tip_bottom if tips else z4y)

    # === Zone 5: Memory Hook (full width banner) ===
    if memory:
        my = z4_bottom + 5
        ml = wrap(memory, fa, uw-2*PAD-60)
        mh = len(ml)*40 + 30
        rr(d, (MG, my, PW-MG, my+mh), 14, fill=(255,248,220), outline=SEC_C[5], w=3)
        icon_brain(d, MG+PAD+20, my+mh//2, 45, SEC_C[5])
        d.text((MG+PAD+50, my+8), "REMEMBER THIS!", fill=SEC_C[5], font=fk)
        ty2 = my + 44
        for ln in ml:
            d.text((MG+PAD+50, ty2), ln, fill=BODY_C, font=fa); ty2 += 40
        z5_bottom = my + mh + 15
    else:
        z5_bottom = z4_bottom

    # === FOOTER ===
    footer_y = z5_bottom + 15
    ft_str = f"Generated {datetime.now().strftime('%Y-%m-%d')}"
    d.text((PW-MG-fx.getbbox(ft_str)[2], footer_y), ft_str, fill=SUB_C, font=fx)
    for i,c in enumerate(SEC_C):
        sw2 = uw//len(SEC_C)
        d.rectangle([MG+i*sw2, footer_y+30, MG+(i+1)*sw2, footer_y+38], fill=c)

    # === Decorative stars in margins ===
    content_bottom = footer_y + 45
    for _ in range(10):
        sx2 = rng.choice([rng.randint(10, MG-15), rng.randint(PW-MG+5, PW-15)])
        sy2 = rng.randint(MG, content_bottom)
        draw_star(d, sx2, sy2, rng.randint(6, 10), SEC_C[rng.randint(0,5)])

    # Crop to content height, then scale to fit A4 if needed
    final_h = content_bottom + 10
    img = img.crop((0, 0, PW, final_h))

    if final_h > PH:
        scale = PH / final_h
        new_w = int(PW * scale)
        img_scaled = img.resize((new_w, PH), Image.LANCZOS)
        img_final = Image.new("RGB", (PW, PH), BG)
        img_final.paste(img_scaled, ((PW - new_w) // 2, 0))
        img = img_final

    out = str(output_path)
    if out.lower().endswith(".pdf"):
        img.save(out, "PDF", resolution=300)
    else:
        img.save(out)


def load_samples():
    samples = []
    for f in sorted(SAMPLES_DIR.glob("*")):
        if f.is_file() and f.suffix in (".txt", ".md", ".json"):
            samples.append(f"--- Sample: {f.name} ---\n{f.read_text()}")
    return "\n\n".join(samples)


def generate_content(topic):
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    samples_text = load_samples()
    style_ctx = ""
    if samples_text:
        style_ctx = f"Style reference:\n{samples_text}\n\n"

    prompt = f"""Create a comprehensive visual one-pager about: {topic}

{style_ctx}Return a JSON object with this EXACT structure:
{{
    "title": "Short title",
    "subtitle": "One-line tagline",
    "blocks": [
        {{"heading": "Section Name", "body": "2-3 concise sentences", "icon": "brain"}},
        // Include 6 blocks. Icons: brain, gear, lightbulb, rocket, target, book, clock, warning, star, check, arrow_right
    ],
    "flow": {{
        "title": "Process/Flow Name",
        "steps": ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5"]
    }},
    "facts": [
        "Interesting stat or fact 1",
        "Interesting stat or fact 2",
        "Interesting stat or fact 3",
        "Interesting stat or fact 4"
    ],
    "keywords": [
        {{"term": "Term1", "definition": "Short definition"}},
        {{"term": "Term2", "definition": "Short definition"}},
        {{"term": "Term3", "definition": "Short definition"}}
    ],
    "tips": [
        "Practical tip 1",
        "Practical tip 2",
        "Practical tip 3"
    ],
    "cheatsheet": [
        "Quick rule or formula 1",
        "Quick rule or formula 2",
        "Quick rule or formula 3",
        "Quick rule or formula 4"
    ],
    "memory_hook": "A memorable analogy, mnemonic, or one-liner that captures the essence of the topic"
}}

Guidelines:
- Keep all text concise (sketchnote style)
- Facts should include specific numbers/stats where possible
- Keywords should be the most important terms to remember
- Tips should be actionable best practices
- Cheatsheet items should be quick-reference rules
- Memory hook should be vivid and sticky

Return ONLY valid JSON."""

    resp = client.messages.create(model="claude-sonnet-4-6", max_tokens=2000,
                                  messages=[{"role":"user","content":prompt}])
    return json.loads(resp.content[0].text)


# -- CLI --

def main():
    parser = argparse.ArgumentParser(description="Generate one-pager PDFs")
    parser.add_argument("topic", help="Topic for the one-pager")
    parser.add_argument("-o", "--output", help="Output filename")
    parser.add_argument("--json-input", help="JSON file instead of API call")
    args = parser.parse_args()
    OUTPUT_DIR.mkdir(exist_ok=True)

    if args.json_input:
        content = json.loads(Path(args.json_input).read_text())
    else:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("Error: ANTHROPIC_API_KEY required", file=sys.stderr); sys.exit(1)
        print(f"Generating one-pager for: {args.topic}")
        content = generate_content(args.topic)

    fn = args.output or f"{args.topic.lower().replace(' ','-')[:50]}.pdf"
    if not fn.endswith(".pdf"): fn += ".pdf"
    out = OUTPUT_DIR / fn

    render(content, out)
    print(f"Saved to: {out}")

if __name__ == "__main__":
    main()

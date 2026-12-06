#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shortcut-series reel engine (1080x1920 @30fps) - Mr. Abouelnaga.

v2 "tuned" template:
  - type sized for phone legibility, content block centred in the safe area
  - every scene carries real motion (staggered entrances, press, wipe, pop)
  - the result beat cross-wipes from the before capture to the after capture
    with a flash and a check badge
  - a save CTA pill lands on the "try it" card (saves over likes)
  - narration pauses over 0.42s are capped at 0.24s (tighter pacing)
  - the intro audio is denoised/EQ'd before mixing
"""
import math, os, re, sys, json, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 30
NAVY     = (14, 73, 99)
NAVY_D   = (10, 52, 71)
ORANGE   = (245, 139, 32)
ORANGE_HI= (250, 165, 80)
RED      = (192, 57, 43)
GREEN    = (30, 132, 73)
GREY     = (154, 166, 174)
GREY_L   = (232, 237, 241)
INK      = (28, 46, 56)
WHITE    = (255, 255, 255)

FD = "/usr/share/fonts/truetype/noto/"
FK  = FD + "NotoKufiArabic-Bold.ttf"
FS  = FD + "NotoSansArabic-Bold.ttf"
FM  = FD + "NotoSansArabic-Medium.ttf"
FL  = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FLR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# ------------------------------------------------------------------ easing
def clamp01(x): return 0.0 if x < 0 else (1.0 if x > 1 else x)
def lerp(a, b, t): return a + (b - a) * t
def ease_out(t):
    t = clamp01(t); return 1 - (1 - t) ** 3
def ease_in_out(t):
    t = clamp01(t); return 3 * t * t - 2 * t * t * t
def ease_out_back(t, s=1.70158):
    t = clamp01(t) - 1; return 1 + t * t * ((s + 1) * t + s)
def seg(t, a, b):
    return clamp01((t - a) / (b - a)) if b > a else 0.0

_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ------------------------------------------------------------------ bidi text
_TOK = re.compile(r'([A-Za-z0-9][A-Za-z0-9+\-.;:/]*)|(\s+)|([^\sA-Za-z0-9]+)')
_AR  = re.compile(r'[\u0600-\u06FF]')

def _tokens(txt):
    out = []
    for m in _TOK.finditer(txt):
        t = m.group(0)
        if m.group(2): out.append((t, 2))
        elif _AR.search(t): out.append((t, 0))
        else: out.append((t, 1))
    return out

_SC = {}
def text_sprite(txt, fpath, size, color, maxw=None, align="center", line_gap=1.42):
    key = (txt, fpath, size, color, maxw, align, line_gap)
    if key in _SC: return _SC[key]
    fa = font(fpath, size)
    fl = font(FL, int(size * 0.92))
    tmp = Image.new("RGB", (10, 10)); d = ImageDraw.Draw(tmp)
    space_w = d.textlength(" ", font=fa)
    def tw(tok, kind):
        return d.textlength(tok, font=(fl if kind == 1 else fa), direction=("rtl" if kind == 0 else "ltr"))
    def line_width(ln):
        return sum(tw(t, k) if k != 2 else space_w for t, k in _tokens(ln))
    lines = [txt]
    if maxw:
        words = txt.split(" ")
        lines, cur = [], ""
        for w_ in words:
            t = (cur + " " + w_).strip()
            if line_width(t) <= maxw or not cur: cur = t
            else: lines.append(cur); cur = w_
        if cur: lines.append(cur)
    widths = [line_width(ln) for ln in lines]
    w = int(max(widths)) + 16
    lh = int(size * line_gap)
    h = lh * len(lines) + int(size * 0.6) + 10
    spr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(spr)
    for i, ln in enumerate(lines):
        base = int(size * 0.78) + i * lh
        x = w - 8
        if align == "center":
            x = (w + widths[i]) / 2 - 7
        for tok, kind in _tokens(ln):
            if kind == 2:
                x -= space_w; continue
            if kind == 1:
                ww = dr.textlength(tok, font=fl, direction="ltr")
                dr.text((x - ww, base), tok, font=fl, fill=color, anchor="ls", direction="ltr")
                x -= ww
            else:
                ww = dr.textlength(tok, font=fa, direction="rtl")
                dr.text((x, base), tok, font=fa, fill=color, anchor="rs", direction="rtl", language="ar")
                x -= ww
    bb = spr.getbbox()
    if bb: spr = spr.crop((0, 0, spr.size[0], min(spr.size[1], bb[3] + 4)))
    _SC[key] = spr
    return spr

def latin_sprite(txt, size, color, bold=True):
    key = ("L", txt, size, color, bold)
    if key in _SC: return _SC[key]
    f = font(FL if bold else FLR, size)
    tmp = Image.new("RGB", (10, 10)); d = ImageDraw.Draw(tmp)
    bb = d.textbbox((0, 0), txt, font=f)
    w, h = bb[2] - bb[0] + 10, bb[3] - bb[1] + 14
    spr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(spr).text((w // 2, h // 2 - bb[1] + 2), txt, font=f, fill=color, anchor="mm")
    _SC[key] = spr
    return spr

def paste_c(im, spr, cx, cy, alpha=1.0, dx=0, dy=0, scale=1.0):
    if alpha <= 0.004: return
    s = spr if spr.mode == "RGBA" else spr.convert("RGBA")
    if scale != 1.0:
        s = s.resize((max(1, int(spr.size[0] * scale)), max(1, int(spr.size[1] * scale))), Image.LANCZOS)
    if alpha < 0.999:
        s = s.copy(); a = s.getchannel("A").point(lambda v: int(v * alpha)); s.putalpha(a)
    im.paste(s, (int(cx - s.size[0] / 2 + dx), int(cy - s.size[1] / 2 + dy)), s)

def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def shadow(im, box, r, spread=8, alpha=30):
    """Soft drop shadow under a rounded box, drawn on its own RGBA layer."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((box[0] - spread, box[1] - spread + 6, box[2] + spread, box[3] + spread + 6),
                        radius=r + spread, fill=(6, 40, 56, alpha))
    lay = lay.filter(ImageFilter.GaussianBlur(spread * 0.7))
    im.paste(lay, (0, 0), lay)

# ------------------------------------------------------------------ widgets
def keycap(label, fs=64, fill=NAVY, tcol=WHITE, pad=(38, 20), press=0.0, radius=16):
    key = ("K", label, fs, fill, tcol, pad, round(press, 2), radius)
    if key in _SC: return _SC[key]
    f = font(FL, fs)
    tmp = Image.new("RGB", (10, 10)); d = ImageDraw.Draw(tmp)
    bb = d.textbbox((0, 0), label, font=f)
    tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
    w = tw_ + pad[0] * 2; h = th_ + pad[1] * 2
    lift = int(7 * (1 - press))
    spr = Image.new("RGBA", (w + 6, h + lift + 8), (0, 0, 0, 0))
    dr = ImageDraw.Draw(spr)
    base = tuple(int(c * 0.72) for c in fill)
    top  = tuple(min(255, int(c * (1.10 if press else 1.0))) for c in fill)
    rr(dr, (3, lift + 6, w + 2, h + lift + 6), radius, fill=base)
    rr(dr, (3, lift, w + 2, h + lift), radius, fill=top)
    dr.text((3 + w / 2, lift + h / 2 - bb[1] + 1), label, font=f, fill=tcol, anchor="mm")
    _SC[key] = spr
    return spr

def keyboard_sprite(hl=(), press=0.0, width=900):
    key = ("KB", tuple(hl), round(press, 2), width)
    if key in _SC: return _SC[key]
    rows = [
        ["Esc","F1","F2","F3","F4","F5","F6","F7","F8","F9","F10","F11","F12"],
        ["1","2","3","4","5","6","7","8","9","0","-","=","Back"],
        ["Tab","Q","W","E","R","T","Y","U","I","O","P","[","]"],
        ["Caps","A","S","D","F","G","H","J","K","L",";","'","Enter"],
        ["Shift","Z","X","C","V","B","N","M",",",".","/","Shift"],
        ["Ctrl","Win","Alt","","Alt","Ctrl"],
    ]
    kw = width / 13.4; kh = int(kw * 1.02); gap = 8
    total_h = len(rows) * (kh + gap)
    spr = Image.new("RGBA", (width + 24, total_h + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    f = font(FL, max(14, int(kw * 0.40)))
    for r, row in enumerate(rows):
        n = len(row)
        span = width if n > 4 else int(width * 0.60)
        x0 = (spr.size[0] - span) // 2
        u = span / n
        y = 12 + r * (kh + gap)
        for i, k in enumerate(row):
            x = x0 + i * u
            w = u - 5
            if k == "": w = u * 2 - 5
            is_hl = bool(k) and any(h.lower() == k.lower() for h in hl)
            fill = ORANGE if is_hl else (250, 251, 253)
            tc = WHITE if is_hl else (86, 102, 112)
            off = int(3 * press) if (is_hl and press > 0) else 0
            rr(d, (x, y + off + 5, x + w, y + kh + off + 5), 9, fill=(226, 232, 236))
            rr(d, (x, y + off, x + w, y + kh + off), 8,
               fill=fill, outline=(None if is_hl else (170, 186, 196)), width=1)
            if k:
                d.text((x + w / 2, y + kh / 2 + off), k, font=f, fill=tc, anchor="mm")
    _SC[key] = spr
    return spr

def pill(txt, fs=48, fill=ORANGE, tcol=WHITE, pad=(46, 26), icon=True):
    key = ("P", txt, fs, fill, tcol, pad, icon)
    if key in _SC: return _SC[key]
    sp = text_sprite(txt, FS, fs, tcol)
    iw = int(fs * 0.62) if icon else 0
    w = sp.size[0] + pad[0] * 2 + (iw + 20 if icon else 0)
    h = max(sp.size[1], int(fs * 1.15)) + pad[1] * 2
    spr = Image.new("RGBA", (w + 10, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    rr(d, (5, 5, w + 5, h + 5), h // 2, fill=fill)
    spr.paste(sp, (int(w + 5 - pad[0] - sp.size[0]), int((h + 10) / 2 - sp.size[1] / 2)), sp)
    if icon:
        bx = w + 5 - pad[0] - sp.size[0] - 20 - iw
        by = (h + 10) / 2 - iw * 0.62
        d.rounded_rectangle((bx, by, bx + iw, by + iw * 1.24), radius=4, fill=tcol)
        d.polygon([(bx, by + iw * 1.24), (bx + iw / 2, by + iw * 0.86), (bx + iw, by + iw * 1.24)], fill=fill)
    _SC[key] = spr
    return spr

def check_badge(size=120, color=GREEN):
    key = ("CK", size, color)
    if key in _SC: return _SC[key]
    spr = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    s = size
    d.ellipse((8, 8, 8 + s, 8 + s), fill=(255, 255, 255, 240))
    d.ellipse((8, 8, 8 + s, 8 + s), outline=color, width=max(4, int(s * 0.07)))
    pts = [(8 + s * 0.27, 8 + s * 0.53), (8 + s * 0.44, 8 + s * 0.70), (8 + s * 0.75, 8 + s * 0.33)]
    d.line(pts, fill=color, width=max(6, int(s * 0.10)), joint="curve")
    _SC[key] = spr
    return spr

def chip(txt, fs=36, fill=NAVY, tcol=WHITE):
    key = ("C", txt, fs, fill, tcol)
    if key in _SC: return _SC[key]
    sp = text_sprite(txt, FS, fs, tcol)
    w = sp.size[0] + 44; h = sp.size[1] + 22
    spr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    rr(d, (0, 0, w - 1, h - 1), h // 2, fill=fill)
    spr.paste(sp, (int(w / 2 - sp.size[0] / 2), int(h / 2 - sp.size[1] / 2)), sp)
    _SC[key] = spr
    return spr

# ------------------------------------------------------------------ chrome
def build_base(logo, handle):
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 13), fill=NAVY)
    d.rectangle((0, 13, W, 22), fill=ORANGE)
    lw = 214; lh = int(logo.size[1] * lw / logo.size[0])
    lg = logo.resize((lw, lh), Image.LANCZOS)
    im.paste(lg, (44, 54), lg if lg.mode == "RGBA" else None)
    fs = latin_sprite(handle, 28, GREY, bold=False)
    paste_c(im, fs, W // 2, 1750)
    return im

def grid_motif(alpha=1.0):
    """Faint sheet grid, used to fill space without clutter."""
    w, h = 900, 430
    spr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    for i in range(0, w, 60):
        d.line((i, 0, i, h), fill=(14, 73, 99, 24), width=2)
    for j in range(0, h, 43):
        d.line((0, j, w, j), fill=(14, 73, 99, 24), width=2)
    d.rectangle((0, 0, w - 1, h - 1), outline=(14, 73, 99, 44), width=3)
    if alpha < 0.999:
        a = spr.getchannel("A").point(lambda v: int(v * alpha)); spr.putalpha(a)
    return spr

def capture_img(crop, box_w, box_h):
    src = Image.open(crop[0]).convert("RGB").crop(tuple(crop[1:5]))
    return src.resize((box_w, box_h), Image.LANCZOS)

def paste_capture(im, img, box, radius=22, border=NAVY):
    x0, y0, x1, y1 = box
    shadow(im, box, radius)
    d = ImageDraw.Draw(im)
    rr(d, (x0 - 4, y0 - 4, x1 + 4, y1 + 4), radius + 4, fill=WHITE)
    im.paste(img, (x0, y0))
    rr(d, (x0 - 4, y0 - 4, x1 + 4, y1 + 4), radius + 4, outline=border, width=4)

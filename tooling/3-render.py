#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render one shortcut reel from a template config.

  python3 tooling/render.py --config tooling/templates/shortcut-series/r3.json \
      --out out/r3_v2.mp4 [--preview DIR --times 1,4,9]
"""
import argparse, json, os, re, subprocess, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from engine import *   # noqa

HANDLE = "mr.aboennaga.im"
PAUSE_CAP = 0.24      # long narration pauses are shortened to this
PAUSE_MIN = 0.42      # only pauses longer than this are touched

# ------------------------------------------------------------------ audio utils
def dur_of(p):
    o = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",p],
                       capture_output=True, text=True).stdout.strip()
    return float(o)

def load_wav(p, sr=48000):
    raw = subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar",str(sr),"-f","s16le","-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0

def write_wav(path, x, sr=48000):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def silences(p, thr_db=-40.0, min_dur=0.18, sr=16000, hop=0.05):
    """Quiet runs measured from the RMS envelope (ffmpeg's silencedetect is too
    strict on TTS output that carries a noise floor)."""
    raw = subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar",str(sr),"-f","s16le","-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    fr = int(hop * sr); n = len(x) // fr
    rms = np.array([np.sqrt((x[i*fr:(i+1)*fr] ** 2).mean() + 1e-12) for i in range(n)])
    db = 20 * np.log10(rms + 1e-9)
    quiet = db < thr_db
    out, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if (j - i) * hop >= min_dur:
                out.append((i * hop, j * hop))
            i = j
        else:
            i += 1
    return out

def tighten_narration(src, dst, sr=48000):
    """Rebuild the narration with long pauses capped, so pacing is tighter.
    Returns (seconds removed, [(orig_start, orig_end), ...] capped gaps)."""
    x = load_wav(src, sr)
    sil = [s for s in silences(src) if (s[1] - s[0]) > PAUSE_MIN]
    if not sil:
        write_wav(dst, x, sr); return 0.0, []
    pieces, cur, removed, caps = [], 0, 0.0, []
    for s, e in sil:
        i0, i1 = int(s * sr), int(e * sr)
        if i1 <= i0 or i0 < cur: continue
        pieces.append(x[cur:i0])
        pieces.append(np.zeros(int(PAUSE_CAP * sr), np.float32))
        removed += (e - s) - PAUSE_CAP
        caps.append((s, e))
        cur = i1
    pieces.append(x[cur:])
    write_wav(dst, np.concatenate(pieces), sr)
    return removed, caps

def map_time(t, caps):
    """Original-timeline time -> tightened-timeline time."""
    shift = 0.0
    for s, e in caps:
        if t > e:
            shift += (e - s) - PAUSE_CAP
        elif t > s:
            return s - shift + min(PAUSE_CAP, t - s)
    return t - shift

def clean_intro(src, dst):
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,
                    "-af","highpass=f=80,lowpass=f=14000,afftdn=nr=6:nf=-32,alimiter=limit=0.97",
                    "-ar","48000","-ac","1",dst], check=True)

def finish_intro(src, dst, sr=48000, ramp_from=3.75, ramp_to=4.55, gain=1.55, fade=0.02):
    """Keep the whole intro line. The closing hook sits at the end and is a few dB
    quieter than the body, so lift it instead of trimming anything."""
    x = load_wav(src, sr)
    n = len(x)
    t = np.arange(n) / sr
    g = np.ones(n, np.float32)
    g[t >= ramp_from] = np.minimum(gain, 1.0 + (gain - 1.0) * (t[t >= ramp_from] - ramp_from) / (ramp_to - ramp_from))
    x = x * g
    k = min(n, int(fade * sr))
    x[-k:] *= np.linspace(1.0, 0.0, k).astype(np.float32)
    x = np.clip(x, -0.98, 0.98)
    write_wav(dst, x, sr)
    return n / sr

def boundaries(lines, ndur, sil):
    """Card starts: prefer the real pauses (pick the k best-spread gaps),
    fall back to proportional character timing when there are too few."""
    mids = [((a + b) / 2, b - a) for a, b in sil if b - a > 0.10]
    k = len(lines) - 1
    if len(mids) >= k:
        best, best_score = None, -1
        n = len(mids)
        def rec(i, chosen):
            nonlocal best, best_score
            if len(chosen) == k:
                gaps = [mids[j][0] for j in chosen]
                if all(gaps[j + 1] - gaps[j] > 0.6 for j in range(len(gaps) - 1)):
                    score = sum(mids[j][1] for j in chosen)
                    if score > best_score: best_score, best = score, gaps
                return
            if i >= n or len(chosen) + (n - i) < k: return
            rec(i + 1, chosen + [i]); rec(i + 1, chosen)
        rec(0, [])
        if best and best[-1] < ndur - 0.5:
            return [max(0.6, b) for b in best]
    total = sum(len(l) for l in lines)
    acc, tgt = 0, []
    for l in lines[:-1]:
        acc += len(l)
        tgt.append(ndur * acc / total)
    mids = [((a + b) / 2) for a, b in sil if b - a > 0.10]
    out, prev = [], 0.0
    for t in tgt:
        cand = [m for m in mids if abs(m - t) <= 1.9 and m - prev >= 0.85]
        b = min(cand, key=lambda m: abs(m - t)) if cand else max(t, prev + 0.85)
        b = min(b, ndur - 0.85)
        out.append(b); prev = b
    return out

def build_bed(total, events, sr=48000):
    n = int(total * sr)
    bed = np.zeros(n, np.float32)
    rng = np.random.default_rng(7)
    bed += np.convolve(rng.normal(0, 1, n).astype(np.float32), np.ones(400, np.float32) / 400, mode="same") * 0.009
    def add(sig, at, gain=1.0):
        i = max(0, int(at * sr)); m = min(len(sig), n - i)
        if m > 0: bed[i:i+m] += sig[:m] * gain
    def click(vel=1.0):
        L = int(0.055 * sr); t = np.arange(L) / sr
        nz = rng.normal(0, 1, L).astype(np.float32) * np.exp(-t * 420)
        th = np.sin(2 * np.pi * 92 * t).astype(np.float32) * np.exp(-t * 55)
        return (nz * 0.55 + th * 0.75) * vel
    def whoosh(L=0.30):
        m = int(L * sr); t = np.arange(m) / sr
        nz = np.convolve(rng.normal(0, 1, m).astype(np.float32), np.ones(24, np.float32) / 24, mode="same")
        env = np.exp(-((t - L * 0.62) ** 2) / (2 * (L * 0.16) ** 2)).astype(np.float32)
        return nz * env * 0.9
    def riser(L=0.85):
        m = int(L * sr); t = np.arange(m) / sr
        f = 220 * (1 + 3.2 * (t / L) ** 2)
        env = (t / L) ** 2
        return (np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.6 +
                rng.normal(0, 1, m).astype(np.float32) * 0.12 * env) * env
    for ev in events:
        if ev[0] == "click":   add(click(ev[3] if len(ev) > 3 else 1.0), ev[1], 0.30)
        elif ev[0] == "whoosh":add(whoosh(), ev[1] - 0.19, 0.13)
        elif ev[0] == "riser": add(riser(), ev[1], 0.10)
        elif ev[0] == "tick":
            L = int(0.09 * sr); t = np.arange(L) / sr
            add((np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 90)).astype(np.float32), ev[1], 0.09)
        elif ev[0] == "settle":
            L = int(0.7 * sr); t = np.arange(L) / sr
            add((np.sin(2 * np.pi * 62 * t) * np.exp(-t * 6)).astype(np.float32), ev[1], 0.15)
    return np.clip(bed, -1, 1)

# ------------------------------------------------------------------ scenes
CAP_BOX = (90, 600, 990, 1294)      # 900 x 694 (matches the source crop)

def row_x(items, gap):
    """Left edge for a row of sprites centred on the canvas."""
    tot = sum(i.size[0] for i in items) + gap * (len(items) - 1)
    return (W - tot) // 2, tot

def sc1(im, t, dur, C):
    enter = lambda a, d=0.34: ease_out(seg(t, a, a + d))
    a = enter(0.02)
    paste_c(im, text_sprite("اختصار كيبورد", FS, 44, ORANGE), W // 2, 430, a, dy=18 * (1 - a))
    x, _ = row_x(C["kc_big"], 28)
    for i, s in enumerate(C["kc_big"]):
        e = ease_out_back(seg(t, 0.16 + 0.10 * i, 0.16 + 0.10 * i + 0.30))
        if e > 0.01:
            paste_c(im, s, x + s.size[0] // 2, 575, clamp01(e * 1.4), scale=0.6 + 0.4 * e)
        x += s.size[0] + 28
    a = enter(0.42, 0.40)
    paste_c(im, text_sprite(C["cfg"]["cards"]["1"]["title"], FK, 80, NAVY, maxw=940),
            W // 2, 790, a, dy=26 * (1 - a))
    a = enter(0.66, 0.45)
    paste_c(im, C["kb_dim"], W // 2, 1290, a * 0.98, scale=0.94 + 0.06 * a)


def sc2(im, t, dur, C):
    enter = lambda a, d=0.34: ease_out(seg(t, a, a + d))
    a = enter(0.0)
    paste_c(im, text_sprite(C["cfg"]["cards"]["2"]["head"], FK, 76, NAVY), W // 2, 405, a, dy=20 * (1 - a))
    y = 545
    for i, ln in enumerate(C["cfg"]["cards"]["2"]["lines"]):
        a = enter(0.18 + 0.16 * i, 0.36)
        sp = text_sprite(ln, FS, 50, INK, maxw=800)
        paste_c(im, sp, W // 2 + 22, y, a, dy=18 * (1 - a))
        if a > 0.05:
            d = ImageDraw.Draw(im)
            cx, cy = W // 2 + 22 - sp.size[0] // 2 - 26, y + 6
            d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=ORANGE)
        y += 104
    a = enter(0.52, 0.45)
    paste_c(im, C["kb_hl"], W // 2, 990, a, scale=0.94 + 0.06 * a)
    x, _ = row_x(C["kc_mid"], 26)
    for i, s in enumerate(C["kc_mid"]):
        a = enter(0.72 + 0.08 * i, 0.30)
        paste_c(im, s, x + s.size[0] // 2, 1430, a, dy=14 * (1 - a))
        x += s.size[0] + 26

def sc3(im, t, dur, C):
    enter = lambda a, d=0.30: ease_out(seg(t, a, a + d))
    press = clamp01((t - 0.55) / 0.10) * (1 - clamp01((t - 0.95) / 0.18))
    a = enter(0.0)
    paste_c(im, text_sprite(C["cfg"]["cards"]["3"]["head"], FS, 52, ORANGE), W // 2, 360, a, dy=16 * (1 - a))
    if press > 0.02:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        r = 190 + 60 * press
        d.ellipse((W // 2 - r, 520 - r * 0.55, W // 2 + r, 520 + r * 0.55),
                  outline=(245, 139, 32, int(90 * press)), width=6)
        im.paste(lay, (0, 0), lay)
    kcs = [keycap(lab, 88, NAVY, WHITE, (44, 24), press) for lab in C["cfg"]["keys"]]
    x, _ = row_x(kcs, 42)
    for i, s in enumerate(kcs):
        e = ease_out_back(seg(t, 0.08 + 0.08 * i, 0.08 + 0.08 * i + 0.28))
        if e > 0.01:
            paste_c(im, s, x + s.size[0] // 2, 520 + int(6 * press), clamp01(e * 1.4), scale=0.65 + 0.35 * e)
        x += s.size[0] + 42
        if i < len(kcs) - 1:
            paste_c(im, latin_sprite("+", 46, ORANGE), x - 21, 520)
    a = enter(0.30, 0.40)
    paste_c(im, keyboard_sprite(C["cfg"]["hl"], press, 900), W // 2, 860, a, scale=0.95 + 0.05 * a)
    a = enter(0.55, 0.40)
    paste_c(im, text_sprite(C["cfg"]["cards"]["3"]["instr"], FS, 52, INK, maxw=880), W // 2, 1420, a, dy=18 * (1 - a))

def sc45(im, t, dur, C, kind):
    enter = lambda a, d=0.30: ease_out(seg(t, a, a + d))
    card = C["cfg"]["cards"][str(kind)]
    a = enter(0.0)
    paste_c(im, text_sprite(card["head"], FS, 52, ORANGE), W // 2, 350, a, dy=16 * (1 - a))
    col = RED if kind == 4 else GREEN
    a = enter(0.10, 0.36)
    paste_c(im, text_sprite(card["line"], FS, 50, col, maxw=900), W // 2, 448, a, dy=18 * (1 - a))
    before, after = C["cap_before"], C["cap_after"]
    x0, y0, x1, y1 = CAP_BOX
    if kind == 4:
        paste_capture(im, before, CAP_BOX)
        paste_c(im, chip("قبل", 34, NAVY), x1 - 52, y0 - 62, 1.0)
    else:
        w_ = ease_in_out(seg(t, 0.34, 0.92))
        if w_ <= 0.001:
            img = before
        elif w_ >= 0.999:
            img = after
        else:
            img = before.copy()
            cut = int(after.size[0] * w_)
            img.paste(after.crop((0, 0, cut, after.size[1])), (0, 0))
        z = 1.0 + 0.025 * ease_out(seg(t, 0.92, 1.40))
        if z > 1.001:
            w2 = int(img.size[0] * z); h2 = int(img.size[1] * z)
            big = img.resize((w2, h2), Image.LANCZOS)
            crop = big.crop(((w2 - img.size[0]) // 2, (h2 - img.size[1]) // 2,
                             (w2 - img.size[0]) // 2 + img.size[0],
                             (h2 - img.size[1]) // 2 + img.size[1]))
            paste_capture(im, crop, CAP_BOX)
        else:
            paste_capture(im, img, CAP_BOX)
        paste_c(im, chip("بعد", 34, GREEN), x1 - 52, y0 - 62, 1.0)
        if 0.30 < t < 0.46:
            lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
            d = ImageDraw.Draw(lay)
            al = int(150 * (1 - (t - 0.30) / 0.16))
            d.rectangle(CAP_BOX, fill=(255, 255, 255, max(0, al)))
            im.paste(lay, (0, 0), lay)
        p = seg(t, 0.92, 1.22)
        if p > 0.01:
            e = ease_out_back(p, 2.2)
            paste_c(im, check_badge(132), x1 - 60, y1 - 60, clamp01(p * 1.6), scale=0.4 + 0.6 * e)

def sc6(im, t, dur, C):
    enter = lambda a, d=0.30: ease_out(seg(t, a, a + d))
    card = C["cfg"]["cards"]["6"]
    a = enter(0.0)
    paste_c(im, text_sprite(card["head"], FK, 76, NAVY), W // 2, 420, a, dy=20 * (1 - a))
    a = enter(0.12, 0.34)
    paste_c(im, text_sprite(card["lines"][0], FS, 52, INK, maxw=860), W // 2, 570, a, dy=18 * (1 - a))
    x, _ = row_x(C["kc_mid"], 26)
    for i, s in enumerate(C["kc_mid"]):
        a = enter(0.30 + 0.08 * i, 0.30)
        paste_c(im, s, x + s.size[0] // 2, 760, a, dy=14 * (1 - a))
        x += s.size[0] + 26
    p = seg(t, 0.50, 0.82)
    if p > 0.01:
        e = ease_out_back(p, 1.5)
        pulse = 1.0 + 0.015 * math.sin(max(0.0, t - 0.82) * 6.0)
        paste_c(im, pill("احفظ الفيديو", 50, ORANGE, WHITE), W // 2, 1010,
                clamp01(p * 1.5), dy=int(34 * (1 - e)), scale=(0.86 + 0.14 * e) * pulse)

def sc7(im, t, dur, C):
    enter = lambda a, d=0.34: ease_out(seg(t, a, a + d))
    a = enter(0.0, 0.45)
    paste_c(im, C["logo_big"], W // 2, 640, a, scale=0.94 + 0.06 * a)
    a = enter(0.20, 0.36)
    paste_c(im, text_sprite(C["cfg"]["cards"]["7"]["name"], FK, 66, NAVY, maxw=940), W // 2, 1250, a, dy=20 * (1 - a))
    a = enter(0.32, 0.36)
    paste_c(im, text_sprite(C["cfg"]["cards"]["7"]["tagline"], FS, 46, GREY, maxw=940), W // 2, 1332, a, dy=16 * (1 - a))
    s = ease_in_out(seg(t, 0.45, 0.85))
    if s > 0.01:
        d = ImageDraw.Draw(im)
        half = int(120 * s)
        d.rounded_rectangle((W // 2 - half, 1400, W // 2 + half, 1409), radius=5, fill=ORANGE)

SCENES = [sc1, sc2, sc3, lambda im, t, d, C: sc45(im, t, d, C, 4),
          lambda im, t, d, C: sc45(im, t, d, C, 5), sc6, sc7]

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview")
    ap.add_argument("--times", default="")
    ap.add_argument("--crf", default="20")
    ap.add_argument("--preset", default="medium")
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    here = os.path.dirname(os.path.abspath(__file__))

    def res(p):
        return p if os.path.isabs(p) else os.path.join(here, p)
    for k in ("logo", "intro"):
        if cfg.get(k): cfg[k] = res(cfg[k])
    for k in ("crop4", "crop5"):
        if cfg.get(k): cfg[k] = [res(cfg[k][0])] + list(cfg[k][1:])
    logo = Image.open(cfg.get("logo") or os.path.join(here, "assets/logo.png")).convert("RGB")
    intro_src = cfg.get("intro") or os.path.join(here, "assets/intro.wav")
    tmpdir = "/tmp/reelv2"; os.makedirs(tmpdir, exist_ok=True)
    intro_clean = os.path.join(tmpdir, "intro_clean.wav")
    narr_tight = os.path.join(tmpdir, "narr_tight.wav")
    clean_intro(intro_src, intro_clean + ".raw.wav")
    intro = finish_intro(intro_clean + ".raw.wav", intro_clean)
    removed, caps = tighten_narration(cfg["narr"], narr_tight)
    ndur = dur_of(narr_tight)
    lines = cfg["nlines"]
    b_orig = boundaries(lines, dur_of(cfg["narr"]), silences(cfg["narr"]))
    b = [map_time(t, caps) for t in b_orig]
    N0 = intro
    starts = [N0 - 0.02] + [N0 - 0.02 + x for x in b]
    tail = 0.70
    total = N0 + ndur + tail
    frames = int(round(total * FPS))
    print("narration %.2f (saved %.2f) intro %.2f total %.2f frames %d" % (ndur, removed, intro, total, frames))
    print("starts", [round(s, 2) for s in starts])

    cfg["hl"] = cfg.get("hl", [])
    C = {"cfg": cfg, "logo_big": logo.resize((720, int(logo.size[1] * 720 / logo.size[0])), Image.LANCZOS),
         "kb_dim": keyboard_sprite((), 0.0, 880),
         "kb_hl": keyboard_sprite(cfg["hl"], 0.0, 900),
         "kc_big": [keycap(k, 82, NAVY, WHITE, (42, 22)) for k in cfg["keys"]],
         "kc_mid": [keycap(k, 72, NAVY, WHITE, (36, 19)) for k in cfg["keys"]],
         "cap_before": capture_img(cfg["crop4"], CAP_BOX[2] - CAP_BOX[0], CAP_BOX[3] - CAP_BOX[1]),
         "cap_after":  capture_img(cfg["crop5"], CAP_BOX[2] - CAP_BOX[0], CAP_BOX[3] - CAP_BOX[1])}
    base = build_base(logo, HANDLE)
    white = Image.new("RGB", (W, H), WHITE)

    press_t = 0.55
    events = [("tick", 2.4)]
    for s in starts[1:]:
        events.append(("whoosh", s))
    events.append(("riser", starts[4] - 0.9))
    events.append(("settle", starts[4] + 0.5))
    events.append(("click", starts[2] + press_t, 1.0))
    events.append(("click", starts[2] + press_t + 0.16, 0.65))
    events.append(("tick", starts[5] + 0.95))

    prev_times = [float(x) for x in a.times.split(",") if x.strip()] if a.times else []
    if a.preview: os.makedirs(a.preview, exist_ok=True)

    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
           "-i","-","-an","-c:v","libx264","-preset",a.preset,"-crf",a.crf,"-maxrate","3400k",
           "-bufsize","6800k","-pix_fmt","yuv420p", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(frames):
        t = i / FPS
        pre_end = starts[0]
        if t < 1.55:
            sc = 0.955 + 0.045 * ease_out(t / 1.55)
            lg = logo.resize((int(1000 * sc), int(logo.size[1] * 1000 * sc / logo.size[0])), Image.LANCZOS)
            im = white.copy()
            im.paste(lg, (W // 2 - lg.size[0] // 2, 560 + (int(logo.size[1] * 1000 / logo.size[0]) - lg.size[1]) // 2))
        elif t < pre_end - 0.50:
            sc = 1.0 + 0.012 * ease_in_out((t - 1.55) / max(0.01, pre_end - 2.05))
            lg = logo.resize((int(1000 * sc), int(logo.size[1] * 1000 * sc / logo.size[0])), Image.LANCZOS)
            im = white.copy()
            im.paste(lg, (W // 2 - lg.size[0] // 2, 560 + (int(logo.size[1] * 1000 / logo.size[0]) - lg.size[1]) // 2))
        elif t < pre_end:
            q = ease_in_out((t - (pre_end - 0.50)) / 0.50)
            im = Image.blend(white, base, q)
        else:
            idx = 0
            for j, s in enumerate(starts):
                if t >= s: idx = j
            im = base.copy()
            loc = t - starts[idx]
            dur = (starts[idx + 1] - starts[idx]) if idx < 6 else tail + 1.0
            SCENES[idx](im, loc, dur, C)
            if idx == 2 and 0.50 < loc < 0.62:
                lay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
                ImageDraw.Draw(lay).rectangle((0, 0, W, H), fill=(255, 255, 255, 26))
                im.paste(lay, (0, 0), lay)
        p.stdin.write(im.tobytes())
        for pt in prev_times:
            if abs(t - pt) < 0.5 / FPS:
                im.save(os.path.join(a.preview, "t_%05.2f.png" % t))
    p.stdin.close(); p.wait()

    sr = 48000
    bed = build_bed(total, events, sr)
    narr_a = load_wav(narr_tight, sr)
    intro_a = load_wav(intro_clean, sr)
    mix = np.zeros(int(total * sr), np.float32)
    m = min(len(intro_a), len(mix)); mix[:m] += intro_a[:m]
    i1 = int(N0 * sr); m2 = min(len(narr_a), len(mix) - i1)
    mix[i1:i1+m2] += narr_a[:m2]
    mix += bed * 0.45
    raw = os.path.join(tmpdir, "mix.wav"); write_wav(raw, mix, sr)
    final = a.out.replace(".mp4", "_final.mp4")
    subprocess.run(["ffmpeg","-v","error","-y","-i",a.out,"-i",raw,"-map","0:v","-map","1:a",
                    "-c:v","copy","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-c:a","aac","-b:a","192k",
                    "-shortest", final], check=True)
    print("wrote", final, "dur", round(total, 2))

if __name__ == "__main__":
    main()

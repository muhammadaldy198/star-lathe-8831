#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Star Lathe No.9: render video.mp4 (60s vertical 720x1280, 24fps).

One comet-rock is clamped in a chrome star lathe and cut, facet by facet,
into a glowing teal-magenta star-gem. The sigil ring lights up; at the end
the jaws open and the finished gem rises clear of the empty lathe while
the small orbiter-bot watches. Every frame is painted by this program
(Pillow + numpy); the soundtrack is original synthesized pads with a
bell arpeggio (AAC). No borrowed media, no real people.

Reproduce:  python3 make_video.py            (writes ./video.mp4)
Preview:    python3 make_video.py --stills DIR  (8 sampled frames)
"""
import argparse
import math
import os
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H, FPS, DUR = 720, 1280, 24, 60.0
CX, CY = 360, 640                      # lathe centre
ROCK_R = 150
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TEAL = (64, 224, 200)
TEAL_L = (190, 255, 240)
MAGENTA = (232, 116, 208)
GOLD = (255, 196, 84)
CHROME = (178, 196, 220)
CHROME_D = (92, 108, 140)
CHROME_L = (226, 238, 255)
ROCK = (122, 116, 128)
ROCK_D = (78, 72, 88)
DEEP = (18, 14, 42)

_rng = random.Random(7394)
_STARS = [(_rng.randrange(W), _rng.randrange(H), _rng.choice([1, 1, 2]))
          for _ in range(140)]
_CRUMBS = [(_rng.randrange(-1, 2), _rng.randrange(-1, 2)) for _ in range(60)]


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def vgrad(top, bot):
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = np.array(top, np.float32)[None, None, :]
    b = np.array(bot, np.float32)[None, None, :]
    arr = (a * (1 - t) + b * t).astype(np.uint8)
    return Image.fromarray(np.repeat(arr, W, axis=1))


def sparse_stars(img, t):
    d = ImageDraw.Draw(img)
    tw = 0.75 + 0.25 * math.sin(t * 1.7)
    col = tuple(int(230 * tw) for _ in range(3))
    for x, y, r in _STARS:
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return img


def nebula(img, cx, cy, r, color, strength=90):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(5):
        rr = int(r * (0.55 + 0.11 * k))
        cc = tuple(min(255, int(c * strength / 100)) for c in color)
        d.ellipse([cx - rr, cy - rr // 2, cx + rr, cy + rr // 2], fill=cc)
    layer = layer.filter(ImageFilter.GaussianBlur(max(6, r * 0.35)))
    img.paste(ImageChops.screen(img, layer), (0, 0))
    return img


def lerpc(a, b, f):
    return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))


def rock_polygon(cx, cy, r, seed_pts):
    return [(cx + x, cy + y) for x, y in seed_pts]


# 8 spokes at fixed angles: rock radii are lumpy, gem radii alternate
# long/short so the morphed outline grows points instead of shrinking.
_ANGLES = [math.radians(a) for a in (-90, -38, 12, 62, 108, 158, 205, 252)]
_ROCK_R = [138, 162, 128, 156, 134, 160, 126, 148]
_GEM_R = [178, 108, 168, 104, 172, 106, 162, 110]


def morph_pts(f):
    """8 spokes lerp rock radius -> gem radius; size stays rock-sized."""
    out = []
    for i in range(8):
        r = _ROCK_R[i] + (_GEM_R[i] - _ROCK_R[i]) * f
        out.append((r * math.cos(_ANGLES[i]), r * math.sin(_ANGLES[i])))
    return out


def body(img, cx, cy, f, t, cut_angle):
    """The workpiece: rough rock morphing into a faceted gem."""
    d = ImageDraw.Draw(img)
    pts = [(cx + x, cy + y) for x, y in morph_pts(f)]
    # body fill: rock grey -> gem split teal/magenta
    d.polygon(pts, fill=lerpc(ROCK, (58, 120, 150), f))
    # faceted shading once cutting starts (brighten early so phase 2 reads;
    # colour lerp lags shape so the rock-to-gem change stays gradual)
    if f > 0.05:
        cf = max(0.0, (f - 0.15) / 0.85)
        cxp, cyp = cx, cy
        for i in range(8):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % 8]
            shade = 0.72 + 0.34 * abs(math.sin(i * 1.3 + cut_angle))
            base = lerpc((130, 112, 150), TEAL if i % 2 == 0 else MAGENTA, cf)
            col = tuple(min(255, int(c * shade)) for c in base)
            d.polygon([(cxp, cyp), (x1, y1), (x2, y2)], fill=col)
    else:
        # rock speckle / craters
        for (dx, dy) in [(-70, -50), (40, -80), (80, 30), (-40, 70), (10, 10)]:
            rr = 16 + 6 * (abs(dx) % 3)
            d.ellipse([cx + dx - rr, cy + dy - rr, cx + dx + rr, cy + dy + rr],
                      fill=ROCK_D)
    # bright cut edge along the top facets (the cutter's progress line)
    if 0.02 < f < 0.98:
        lit = int(8 * f)
        for i in range(lit):
            d.line([pts[i], pts[(i + 1) % 8]], fill=(255, 252, 230), width=5)
    # outline
    d.line(pts + [pts[0]], fill=lerpc(ROCK_D, (240, 255, 252), f), width=6)
    # glowing core appears as the gem clears
    if f > 0.45:
        core = Image.new("RGB", img.size, (0, 0, 0))
        cd = ImageDraw.Draw(core)
        cr = int(46 * (f - 0.45) * 1.8)
        cd.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(120, 230, 220))
        core = core.filter(ImageFilter.GaussianBlur(18))
        img.paste(ImageChops.screen(img, core), (0, 0))
    return img


def sigil_ring(img, cx, cy, r, lit_frac, t):
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CHROME_D, width=10)
    d.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14],
              outline=CHROME, width=4)
    n = 24
    for k in range(n):
        a = k * math.pi / 12 + t * 0.06
        on = (k % n) < lit_frac * n
        col = TEAL_L if on else CHROME_D
        wd = 6 if on else 3
        r1 = r - 34
        r2 = r - (58 if k % 3 == 0 else 46)
        d.line([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                (cx + r2 * math.cos(a), cy + r2 * math.sin(a))], fill=col, width=wd)
    return img


def lathe(img, cx, cy, open_frac, spin):
    """Pedestal lathe below + three chuck jaws whose grip opens at the end."""
    d = ImageDraw.Draw(img)
    # pedestal trapezoid
    d.polygon([(cx - 190, 1215), (cx + 190, 1215), (cx + 120, 985), (cx - 120, 985)],
              fill=CHROME_D)
    d.polygon([(cx - 190, 1215), (cx + 190, 1215), (cx + 120, 985), (cx - 120, 985)],
              outline=CHROME_L, width=5)
    d.rectangle([cx - 150, 1155, cx + 150, 1215], fill=(30, 28, 58))
    # neck column to the chuck
    d.rectangle([cx - 34, 830, cx + 34, 990], fill=CHROME_D)
    d.rectangle([cx - 34, 830, cx + 34, 990], outline=CHROME_L, width=4)
    # cutter arm from the left, tip near the workpiece edge
    tipx = cx - 168 + int(26 * math.sin(spin))
    d.line([(cx - 330, 700), (tipx, cy - 60)], fill=CHROME_L, width=18)
    d.ellipse([tipx - 16, cy - 76, tipx + 16, cy - 44], fill=GOLD)
    # three jaws at 90/210/330 deg; open_frac moves them outward/up
    for adeg in (90, 210, 330):
        a = math.radians(adeg)
        rr = ROCK_R + 34 + int(120 * open_frac)
        jx = int(cx + rr * math.cos(a))
        jy = int(cy + rr * math.sin(a)) - int(60 * open_frac)
        # arm from ring to jaw tip
        ring_r = rr + 70
        ax = int(cx + ring_r * math.cos(a))
        ay = int(cy + ring_r * math.sin(a)) - int(60 * open_frac)
        d.line([(ax, ay), (jx, jy)], fill=CHROME, width=20)
        d.polygon([(jx - 26, jy), (jx + 26, jy), (jx, jy + (44 if adeg == 90 else -20))],
                  fill=GOLD if adeg == 90 else CHROME_L)
    return img


def orbiter(img, t, f):
    """Small round companion bot; its eye cycles teal->gold->magenta with phase."""
    bx = int(560 + 26 * math.sin(t * 0.9))
    by = int(300 + 20 * math.cos(t * 1.3))
    d = ImageDraw.Draw(img)
    d.ellipse([bx - 52, by - 52, bx + 52, by + 52], fill=CHROME_D)
    d.ellipse([bx - 44, by - 44, bx + 44, by + 44], fill=CHROME_L)
    d.ellipse([bx - 30, by - 34, bx + 30, by + 18], fill=(16, 14, 40))
    eye = TEAL_L if f < 0.5 else (GOLD if f < 0.85 else MAGENTA)
    d.ellipse([bx - 13, by - 20, bx + 13, by + 6], fill=eye)
    # little ears + antenna
    d.ellipse([bx - 66, by - 28, bx - 40, by - 2], fill=CHROME)
    d.ellipse([bx + 40, by - 28, bx + 66, by - 2], fill=CHROME)
    d.line([(bx, by - 52), (bx, by - 78)], fill=CHROME_L, width=5)
    d.ellipse([bx - 7, by - 88, bx + 7, by - 74], fill=eye)
    # hover glow
    glow = Image.new("RGB", img.size, (0, 0, 0))
    ImageDraw.Draw(glow).ellipse([bx - 40, by + 46, bx + 40, by + 66], fill=(60, 90, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    img.paste(ImageChops.screen(img, glow), (0, 0))
    return img


def rays(img, cx, cy, t, strength):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(10):
        a = t * 0.2 + k * math.pi / 5
        x = int(cx + 330 * math.cos(a)); y = int(cy + 330 * math.sin(a))
        d.line([(cx, cy), (x, y)], fill=(70, 60, 50), width=7)
    layer = layer.filter(ImageFilter.GaussianBlur(6))
    img.paste(ImageChops.screen(img, layer), (0, 0))
    return img


def plaque(img, text):
    d = ImageDraw.Draw(img)
    f = _font(SERIF, 34)
    bb = d.textbbox((0, 0), text, font=f)
    tw = bb[2] - bb[0]
    x0 = CX - tw // 2 - 22
    y0 = 1068
    d.rounded_rectangle([x0, y0, x0 + tw + 44, y0 + 58], radius=12, fill=(20, 16, 48))
    d.rounded_rectangle([x0, y0, x0 + tw + 44, y0 + 58], radius=12, outline=GOLD, width=3)
    d.text((x0 + 22, y0 + 10), text, font=f, fill=(255, 240, 200))
    return img


PHASES = [
    "STAR LATHE No.9",
    "ROUGH ROCK CLAMPED",
    "FIRST CUT",
    "FACETS 3 OF 8",
    "FACETS 6 OF 8",
    "CORE CLEAR",
    "GEM COMPLETE",
    "LIFT — STAR GEM",
]

# pos(hit)                     frame (t=1/final), gem cy, open, plaque index
def frame(t):
    """t in seconds 0..60. Phase f: 0 at t=4, 1 at t=38; lift after t=44."""
    f = min(1.0, max(0.0, (t - 4.0) / 34.0))
    lift = min(1.0, max(0.0, (t - 44.0) / 10.0))
    open_frac = min(1.0, max(0.0, (t - 46.0) / 8.0))
    img = vgrad((126, 84, 168), (24, 18, 58))
    nebula(img, 180, 900, 300, (226, 110, 200), 60)
    nebula(img, 560, 220, 260, (64, 200, 210), 55)
    sparse_stars(img, t)
    gy = int(CY - 150 * lift)
    sigil_ring(img, CX, CY, 262, min(1.0, f * 1.15), t)
    if lift > 0.3:
        rays(img, CX, gy, t, lift)
    img = body(img, CX, gy, f, t, t * 0.4)
    lathe(img, CX, CY, open_frac, t)
    # rock crumbs fall while cutting
    if 0.02 < f < 0.95:
        d = ImageDraw.Draw(img)
        for i, (dx, dy) in enumerate(_CRUMBS[:36]):
            yy = int(CY - 60 + ((t * 60 + i * 37) % 260))
            d.ellipse([CX - 190 + dx * 6 + (i * 13) % 60, yy,
                       CX - 182 + dx * 6 + (i * 13) % 60, yy + 7], fill=ROCK)
    img = orbiter(img, t, max(f, lift))
    idx = min(7, int(t / 7.5))
    img = plaque(img, PHASES[idx])
    return img


def audio():
    sr = 44100
    n = int(DUR * sr)
    t = np.arange(n) / sr
    out = np.zeros(n, dtype=np.float32)
    # slow synth pads (Am - F - C - G roots, original progression of sines)
    roots = [110.0, 87.31, 130.81, 98.0]
    seg = DUR / 4
    for i, r in enumerate(roots):
        m = (t >= i * seg) & (t < (i + 1) * seg)
        env = np.sin(np.pi * (t[m] - i * seg) / seg) ** 2
        out[m] += 0.16 * env * (np.sin(2 * np.pi * r * t[m])
                                + 0.5 * np.sin(2 * np.pi * r * 2 * t[m])
                                + 0.25 * np.sin(2 * np.pi * r * 3 * t[m]))
    # bell arpeggio on the pentatonic ladder, one note per 2.5 s
    scale = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
    for k in range(24):
        start = int((k * 2.5 + 0.4) * sr)
        ln = int(2.2 * sr)
        if start + ln > n:
            break
        tt = np.arange(ln) / sr
        note = scale[(k * 2 + k // 5) % len(scale)]
        out[start:start + ln] += (0.22 * np.exp(-tt * 1.6)
                                  * np.sin(2 * np.pi * note * tt))
    # soft whoosh lift at the end (filtered noise swell)
    rng = np.random.RandomState(9)
    nz = rng.randn(n).astype(np.float32)
    nz = np.convolve(nz, np.ones(400, np.float32) / 400, mode="same")
    env = np.clip((t - 44.0) / 10.0, 0, 1) ** 2
    out += 0.10 * env * nz
    out = np.clip(out, -0.9, 0.9)
    return (out * 32767).astype(np.int16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default=None)
    ap.add_argument("--out", default="video.mp4")
    args = ap.parse_args()
    if args.stills:
        os.makedirs(args.stills, exist_ok=True)
        for i in range(8):
            frame((i + 0.5) * DUR / 8).save(os.path.join(args.stills, f"still-{i}.png"))
        print("stills written to", args.stills)
        return
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-f", "s16le", "-ar", "44100", "-ac", "1", "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium",
           "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-shortest", args.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        pcm = audio()
        p.stdin.write(pcm.tobytes())
        for k in range(int(DUR * FPS)):
            img = frame(k / FPS)
            p.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
    finally:
        p.stdin.close()
    rc = p.wait()
    print("ffmpeg rc", rc, "->", args.out)
    if rc != 0:
        raise SystemExit(rc)


if __name__ == "__main__":
    main()

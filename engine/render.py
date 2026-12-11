import math, random, json, os, sys, subprocess, re, wave
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'Poppins-Bold.ttf')
@lru_cache(None)
def F(sz): return ImageFont.truetype(FONT, max(8, int(sz)))

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, x): return a + (b - a) * x
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def ob(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def ph(t, a, b): return clamp((t - a) / (b - a))
def sh(c, f): return tuple(int(max(0, min(255, v * f))) for v in c)

def vgrad(stops):
    ys = [s[0] for s in stops]
    arr = np.zeros((H, 3), np.float32)
    for ch in range(3):
        arr[:, ch] = np.interp(np.arange(H), ys, [s[1][ch] for s in stops])
    arr = np.repeat(arr[:, None, :], W, axis=1).astype(np.uint8)
    return Image.fromarray(arr, 'RGB')

# ---------------- 2.5D primitives ----------------
def box(d, x, y, w, h, dep, c, r=0, top=1.22, side=0.68):
    if w <= 0 or h <= 0: return
    ox, oy = dep * 0.5, -dep * 0.42
    d.polygon([(x + w, y), (x + w + ox, y + oy), (x + w + ox, y + h + oy), (x + w, y + h)], fill=sh(c, side))
    d.polygon([(x, y), (x + ox, y + oy), (x + w + ox, y + oy), (x + w, y)], fill=sh(c, top))
    if r: d.rounded_rectangle((x, y, x + w, y + h), r, fill=c)
    else: d.rectangle((x, y, x + w, y + h), fill=c)

DARK = (34, 30, 52)
def person(d, cx, gy, s, t, c, expr='smile', ral=0.0, rar=0.0, walk=0.0):
    u = s
    lw, lh, tw, th, aw, ah, hd, dep = 44*u, 86*u, 112*u, 124*u, 34*u, 112*u, 104*u, 40*u
    bob = math.sin(t * 3.2) * 2.5 * u
    sw = math.sin(t * 9) * walk
    d.ellipse((cx - 85*u, gy - 12*u, cx + 85*u, gy + 14*u), fill=(0, 0, 0)) if False else None
    ly = gy - lh
    box(d, cx - lw - 2*u, ly - max(0, sw) * 18*u, lw, lh, dep, c['pants'])
    box(d, cx + 2*u, ly - max(0, -sw) * 18*u, lw, lh, dep, c['pants'])
    ty = gy - lh - th + bob
    for sx, rz in ((-1, ral), (1, rar)):
        ax = cx - tw/2 - aw - 3*u if sx < 0 else cx + tw/2 + 3*u
        ay = ty + 6*u - rz * ah * 0.8
        box(d, ax, ay, aw, ah, dep * 0.8, c['shirt'])
        box(d, ax, ay + ah - 28*u, aw, 28*u, dep * 0.8, c['skin'])
    box(d, cx - tw/2, ty, tw, th, dep, c['shirt'])
    if c.get('stripe'):
        d.rectangle((cx - tw/2, ty + th*0.55, cx + tw/2, ty + th*0.55 + 16*u), fill=c['stripe'])
    if c.get('vest'):
        d.rectangle((cx - tw/2 + 10*u, ty, cx - tw/2 + 28*u, ty + th), fill=c['vest'])
        d.rectangle((cx + tw/2 - 28*u, ty, cx + tw/2 - 10*u, ty + th), fill=c['vest'])
    hx, hy = cx - hd/2, ty - hd + 8*u
    box(d, hx, hy, hd, hd, dep, c['skin'], r=int(20*u))
    ey, ex = hy + hd * 0.40, hd * 0.22
    my = hy + hd * 0.68
    blink = (t % 3.4) > 3.28
    for sx in (-1, 1):
        px = cx + sx * ex
        if expr == 'cheer':
            d.arc((px - 11*u, ey - 8*u, px + 11*u, ey + 14*u), 200, 340, fill=DARK, width=int(5*u))
        elif blink:
            d.line((px - 9*u, ey, px + 9*u, ey), fill=DARK, width=int(5*u))
        else:
            d.ellipse((px - 8*u, ey - 12*u, px + 8*u, ey + 12*u), fill=DARK)
    if c.get('glasses'):
        for sx in (-1, 1):
            px = cx + sx * ex
            d.rounded_rectangle((px - 18*u, ey - 18*u, px + 18*u, ey + 18*u), int(6*u), outline=(40, 40, 60), width=int(4*u))
        d.line((cx - ex + 18*u, ey, cx + ex - 18*u, ey), fill=(40, 40, 60), width=int(4*u))
    if expr in ('smile',):
        d.arc((cx - 22*u, my - 14*u, cx + 22*u, my + 16*u), 20, 160, fill=DARK, width=int(5*u))
    elif expr == 'open':
        d.ellipse((cx - 16*u, my - 8*u, cx + 16*u, my + 24*u), fill=(120, 30, 40))
    elif expr == 'o':
        d.ellipse((cx - 9*u, my - 4*u, cx + 9*u, my + 16*u), fill=(120, 30, 40))
    elif expr == 'cheer':
        d.ellipse((cx - 22*u, my - 10*u, cx + 22*u, my + 26*u), fill=(120, 30, 40))
    else:
        d.line((cx - 14*u, my + 4*u, cx + 14*u, my + 4*u), fill=DARK, width=int(5*u))
    kind, col = c['hat']
    if kind == 'cap':
        box(d, hx - 3*u, hy - 26*u, hd + 6*u, 34*u, dep + 6*u, col, r=int(10*u))
        box(d, hx - 3*u, hy + 4*u, hd + 6*u, 10*u, dep + 20*u, col, top=1.1)
    elif kind == 'hard':
        box(d, hx - 4*u, hy - 34*u, hd + 8*u, 46*u, dep + 8*u, col, r=int(18*u))
        box(d, cx - 12*u, hy - 46*u, 24*u, 16*u, dep, col)
    elif kind == 'hair':
        box(d, hx - 12*u, hy + 10*u, 18*u, 56*u, dep, col, r=int(6*u))
        box(d, hx + hd - 6*u, hy + 10*u, 18*u, 56*u, dep, col, r=int(6*u))
        box(d, hx - 4*u, hy - 22*u, hd + 8*u, 40*u, dep + 4*u, col, r=int(14*u))

def shadow(d, cx, gy, w, col): d.ellipse((cx - w, gy - 14, cx + w, gy + 16), fill=col)

def bubble(d, cx, cy, w, h, text, fs, p, tailx=0):
    s = ob(p)
    if s < 0.06: return
    w2, h2 = w * s, h * s
    d.polygon([(cx - 26*s, cy + h2/2 - 4), (cx + 26*s, cy + h2/2 - 4), (cx + tailx*s, cy + h2/2 + 52*s)], fill=(255, 255, 255), outline=(30, 30, 50))
    d.rounded_rectangle((cx - w2/2, cy - h2/2, cx + w2/2, cy + h2/2), 30*s, fill=(255, 255, 255), outline=(30, 30, 50), width=6)
    d.polygon([(cx - 22*s, cy + h2/2 - 8), (cx + 22*s, cy + h2/2 - 8), (cx + tailx*s*0.9, cy + h2/2 + 44*s)], fill=(255, 255, 255))
    d.text((cx, cy), text, font=F(fs * s), fill=(30, 30, 50), anchor='mm')

def pill(d, cx, cy, w, h, text, fs, fill, tc=(255, 255, 255), s=1.0):
    if s < 0.05: return
    w, h = w * s, h * s
    d.rounded_rectangle((cx - w/2, cy - h/2, cx + w/2, cy + h/2), h/2, fill=fill)
    d.text((cx, cy), text, font=F(fs * s), fill=tc, anchor='mm')

def window(d, x, y, w, h, addr, cursor=''):
    d.rounded_rectangle((x + 14, y + 20, x + w + 14, y + h + 20), 30, fill=(20, 16, 50))
    d.rounded_rectangle((x, y, x + w, y + h), 30, fill=(250, 250, 255))
    d.rounded_rectangle((x, y, x + w, y + 84), 30, fill=(226, 228, 244))
    d.rectangle((x, y + 50, x + w, y + 84), fill=(226, 228, 244))
    for i, cc in enumerate([(255, 96, 92), (255, 189, 68), (0, 202, 78)]):
        d.ellipse((x + 30 + i*44, y + 28, x + 58 + i*44, y + 56), fill=cc)
    d.rounded_rectangle((x + 30, y + 104, x + w - 30, y + 176), 36, fill=(238, 240, 252), outline=(190, 196, 230), width=4)
    d.text((x + 76, y + 140), addr + cursor, font=F(40), fill=(40, 44, 80), anchor='lm')

# ---------------- backgrounds ----------------
@lru_cache(None)
def bg_dusk():
    im = vgrad([(0, (30, 28, 84)), (700, (120, 70, 140)), (1150, (244, 150, 130)), (1249, (252, 190, 130)),
                (1250, (70, 130, 92)), (1500, (52, 104, 78)), (H, (30, 64, 56))])
    d = ImageDraw.Draw(im); r = random.Random(3)
    for _ in range(60):
        x, y, rr = r.randint(0, W), r.randint(0, 760), r.choice([2, 2, 3])
        d.ellipse((x, y, x + rr, y + rr), fill=(255, 244, 220))
    d.ellipse((880, 120, 980, 220), fill=(255, 244, 214))
    x = -20
    while x < W:
        w, hg = r.randint(110, 180), r.randint(110, 260)
        d.rectangle((x, 1250 - hg, x + w, 1250), fill=(46, 30, 80))
        d.polygon([(x - 8, 1250 - hg), (x + w/2, 1250 - hg - 50), (x + w + 8, 1250 - hg)], fill=(58, 36, 92))
        for _ in range(3):
            wx, wy = x + r.randint(14, w - 34), 1250 - hg + r.randint(20, hg - 40)
            d.rectangle((wx, wy, wx + 18, wy + 22), fill=(255, 214, 120))
        x += w + r.randint(-10, 20)
    return im

@lru_cache(None)
def bg_library():
    im = vgrad([(0, (240, 220, 176)), (1250, (222, 196, 150)), (1251, (160, 108, 70)), (H, (120, 80, 52))])
    d = ImageDraw.Draw(im); r = random.Random(7)
    pal = [(200, 70, 70), (70, 120, 200), (80, 170, 100), (230, 180, 60), (150, 90, 190), (240, 130, 70)]
    for y in (420, 640, 860, 1080):
        x = 0
        while x < W:
            bw, bh = r.randint(26, 50), r.randint(120, 190)
            d.rectangle((x, y - bh, x + bw, y), fill=r.choice(pal)); x += bw + 3
        d.rectangle((0, y, W, y + 24), fill=(110, 72, 42))
    for yy in range(1280, H, 70): d.line((0, yy, W, yy), fill=(104, 68, 44), width=4)
    d.rectangle((0, 1236, W, 1262), fill=(110, 72, 42))
    return im

@lru_cache(None)
def bg_day():
    im = vgrad([(0, (96, 184, 255)), (640, (190, 232, 255)), (641, (120, 206, 110)), (H, (70, 160, 80))])
    d = ImageDraw.Draw(im); r = random.Random(5)
    for cx, cy in ((200, 200), (700, 320), (900, 140), (420, 470)):
        for k in range(3):
            d.rounded_rectangle((cx + k*50 - 60, cy - k % 2 * 24 - 24, cx + k*50 + 70, cy + 24), 24, fill=(255, 255, 255))
    for i in range(6):
        cx = 100 + i * 200; d.polygon([(cx - 160, 641), (cx, 520 + (i % 2) * 40), (cx + 160, 641)], fill=(96, 186, 96))
    d.polygon([(480, 640), (600, 640), (900, H), (180, H)], fill=(236, 222, 180))
    for i in range(1, 22):
        f = (i / 22) ** 1.7; y = 640 + (H - 640) * f
        l, rr = 480 - 300 * f, 600 + 300 * f
        d.line((l, y, rr, y), fill=(208, 192, 150), width=int(2 + 5 * f))
    return im

@lru_cache(None)
def bg_server():
    im = vgrad([(0, (14, 20, 48)), (1150, (30, 40, 86)), (1151, (32, 44, 92)), (H, (22, 30, 66))])
    d = ImageDraw.Draw(im)
    for i in range(1, 14):
        f = (i / 14) ** 1.8; y = 1150 + (H - 1150) * f; d.line((0, y, W, y), fill=(52, 70, 140), width=3)
    for k in range(-10, 11): d.line((540 + k * 30, 1150, 540 + k * 220, H), fill=(52, 70, 140), width=3)
    return im

@lru_cache(None)
def shade_mask():
    a = np.zeros((H, W), np.uint8)
    col = np.interp(np.arange(H), [0, 1350, H], [0, 0, 120]).astype(np.uint8)
    a[:] = col[:, None]
    return Image.fromarray(a, 'L')

PAL = [(255, 99, 99), (255, 186, 64), (86, 200, 120), (80, 160, 255), (190, 110, 255)]
PLAYER = dict(skin=(255, 214, 170), shirt=(255, 140, 64), pants=(60, 70, 120), hat=('cap', (255, 208, 64)), stripe=(255, 255, 255))
DNSC = dict(skin=(240, 200, 160), shirt=(150, 100, 200), pants=(70, 60, 100), hat=('hair', (200, 200, 210)), glasses=True, stripe=(230, 210, 255))
WORK = dict(skin=(230, 180, 140), shirt=(60, 160, 90), pants=(50, 60, 80), hat=('hard', (255, 200, 40)), vest=(255, 235, 90))

# ---------------- scenes ----------------
WX, WY, WW = 110, 360, 860
def s1(t, dur):
    im = bg_dusk().copy(); d = ImageDraw.Draw(im)
    wy = WY + (1 - ob(ph(t, 0, 0.5))) * -500
    typed = 'example.com'; n = int(clamp((t - 0.45) / 1.3) * len(typed))
    window(d, WX, wy, WW, 640, typed[:n], '|' if int(t * 2.5) % 2 == 0 and t < 2.4 else '')
    if t > 1.0:
        off = (1 - eo(ph(t, 1.0, 1.4))) * 80
        pr = ph(t, 2.0, 2.12) - ph(t, 2.25, 2.4)
        kx, ky = WX + WW/2 - 140, wy + 330 + off
        box(d, kx, ky + pr * 16, 280, 120, 34 - pr * 22, (70, 76, 120), r=18)
        d.text((kx + 140, ky + 60 + pr * 16), 'ENTER', font=F(50), fill=(255, 255, 255), anchor='mm')
    if t > 2.45:
        for i in range(3):
            b = abs(math.sin((t - i * 0.15) * 6)) * 40
            box(d, WX + WW/2 - 70 + i * 52, wy + 520 - b, 34, 34, 22, PAL[i + 1])
    shadow(d, 540, 1430, 90, (40, 84, 64))
    person(d, 540, 1430, 1.0, t, PLAYER, 'o' if t > 2.4 else 'smile', rar=0.9 * (ph(t, 1.9, 2.1) - ph(t, 2.3, 2.5)))
    if t > 3.2:
        sc = ob(ph(t, 3.2, 3.5)); yy = 1130 + math.sin(t * 4) * 8
        d.text((760, yy), '?', font=F(150 * sc), fill=(255, 222, 64), anchor='mm', stroke_width=8, stroke_fill=(40, 30, 70))
    return im

def library_base(t, p_expr, ral_d=0.3):
    im = bg_library().copy(); d = ImageDraw.Draw(im)
    sy = (1 - ob(ph(t, 0, 0.5))) * -300
    d.rounded_rectangle((120, 90 + sy, 960, 300 + sy), 30, fill=(255, 208, 64), outline=(120, 80, 20), width=8)
    d.text((540, 160 + sy), 'DNS', font=F(96), fill=(60, 40, 10), anchor='mm')
    d.text((540, 244 + sy), "THE INTERNET'S PHONEBOOK", font=F(40), fill=(60, 40, 10), anchor='mm')
    return im, d

def library_chars(d, t, pexpr, dexpr, pcheer=0.0):
    shadow(d, 260, 1340, 85, (96, 62, 40)); person(d, 260, 1340, 0.95, t, PLAYER, pexpr, rar=pcheer, ral=pcheer)
    person(d, 800, 1300, 0.95, t, DNSC, dexpr, rar=0.25 + 0.25 * math.sin(t * 2))
    box(d, 560, 1190, 500, 160, 50, (150, 98, 56))
    box(d, 640, 1140, 140, 50, 30, (255, 255, 255)); box(d, 790, 1140, 140, 50, 30, (255, 255, 255))
    d.line((790, 1140, 790, 1190), fill=(120, 100, 90), width=5)
    for k in range(3): d.line((655, 1154 + k*12, 770, 1154 + k*12), fill=(190, 190, 200), width=3); d.line((805, 1154 + k*12, 920, 1154 + k*12), fill=(190, 190, 200), width=3)
    a = (t * 2.4) % math.pi; c = math.cos(a); sn = math.sin(a)
    d.polygon([(790, 1140), (790 + 140 * c, 1140 - 40 * sn), (790 + 140 * c, 1190 - 40 * sn), (790, 1190)], fill=(248, 248, 255), outline=(170, 170, 190))

def s2(t, dur):
    im, d = library_base(t, 'smile')
    library_chars(d, t, 'smile', 'smile')
    bubble(d, 330, 850, 440, 150, 'example.com?', 46, ph(t, 0.9, 1.25), tailx=-30)
    return im

def house(d, cx, gy, s, col=(238, 112, 88)):
    box(d, cx - 100*s, gy - 150*s, 200*s, 150*s, 50*s, col)
    d.polygon([(cx - 120*s, gy - 150*s), (cx, gy - 240*s), (cx + 120*s, gy - 150*s)], fill=(120, 60, 70))
    d.rectangle((cx - 20*s, gy - 90*s, cx + 20*s, gy), fill=(100, 60, 40))
    d.rectangle((cx - 80*s, gy - 120*s, cx - 44*s, gy - 84*s), fill=(255, 226, 140))
    d.rectangle((cx + 44*s, gy - 120*s, cx + 80*s, gy - 84*s), fill=(255, 226, 140))

def s3(t, dur):
    im, d = library_base(t, 'smile')
    hp = ob(ph(t, 2.7, 3.1))
    library_chars(d, t, 'cheer' if hp > 0.5 else 'smile', 'open' if 0.8 < t < 2.4 else 'smile', pcheer=0.9 * hp if hp > 0.5 else 0)
    bubble(d, 690, 880, 600, 170, '93.184.216.34', 56, ph(t, 0.8, 1.15), tailx=40)
    if hp > 0.02:
        house(d, 260, 880 - (1 - hp) * 200, 0.95)
        pill(d, 260, 935 - (1 - hp) * 200, 300, 60, '93.184.216.34', 30, (255, 255, 255), (30, 30, 50), s=hp)
    return im

def router(d, cx, gy, s, led):
    box(d, cx - 55*s, gy - 70*s, 110*s, 70*s, 50*s, (70, 80, 140))
    for sx in (-1, 1): d.line((cx + sx*30*s, gy - 70*s, cx + sx*44*s, gy - 150*s), fill=(40, 44, 80), width=max(2, int(6*s)))
    d.ellipse((cx - 36*s, gy - 44*s, cx - 20*s, gy - 28*s), fill=(90, 255, 120) if led else (40, 90, 60))
    d.rectangle((cx - 4*s, gy - 44*s, cx + 30*s, gy - 36*s), fill=(160, 170, 230))

def server_tower(d, cx, gy, s, t):
    box(d, cx - 70*s, gy - 260*s, 140*s, 260*s, 70*s, (40, 60, 130))
    for i in range(5):
        y = gy - 240*s + i * 48*s
        d.rectangle((cx - 56*s, y, cx + 56*s, y + 34*s), fill=(60, 84, 170))
        led = random.Random(int(t * 5) + i).random() > 0.4
        d.ellipse((cx + 30*s, y + 10*s, cx + 44*s, y + 24*s), fill=(90, 255, 120) if led else (40, 90, 60))

def pscale(y): return lerp(0.36, 1.3, (y - 640) / (H - 640))
def hw(y): return lerp(60, 360, (y - 640) / (H - 640))
ROUTES = [(0.26, 1), (0.52, -1), (0.78, 1)]
def fy(f): return 1830 - 1180 * f

def s4(t, dur):
    im = bg_day().copy(); d = ImageDraw.Draw(im)
    items = []
    near = lambda f: any(abs(((t - (0.6 + i * 0.42)) / 3.6) - f) < 0.035 for i in range(5))
    for f, side in ROUTES:
        y = fy(f); s = pscale(y); x = 540 + side * (hw(y) + 95 * s)
        items.append((y, lambda y=y, s=s, x=x, f=f: router(d, x, y, s * 1.3, near(f))))
    items.append((fy(1.0), lambda: server_tower(d, 540, fy(1.0), pscale(fy(1.0)) * 1.5, t)))
    items.append((1780, lambda: house(d, 190, 1780, 1.5)))
    for i in range(5):
        q = clamp((t - (0.6 + i * 0.42)) / 3.6)
        if q <= 0 or q >= 1: continue
        f = 0.02 + 0.96 * q; y = fy(f); s = pscale(y)
        hop = abs(math.sin(q * math.pi * 8)) * 80 * s
        items.append((y, lambda i=i, y=y, s=s, hop=hop: (box(d, 540 - 30*s*1.4, y - 60*s*1.4 - hop, 60*s*1.4, 60*s*1.4, 36*s*1.4, PAL[i], r=int(6*s)),
                        d.text((540, y - 30*s*1.4 - hop), str(i + 1), font=F(36 * s * 1.4), fill=(255, 255, 255), anchor='mm'))))
    for _, fn in sorted(items, key=lambda a: a[0]): fn()
    pill(d, 190, 1370, 180, 56, 'YOU', 32, (255, 140, 64), s=ob(ph(t, 0.2, 0.5)))
    pill(d, 540, 430, 260, 60, 'SERVER', 34, (40, 60, 130), s=ob(ph(t, 0.3, 0.6)))
    if t > 1.2:
        pill(d, 230, fy(0.52) - 120, 230, 52, 'ROUTER', 28, (70, 80, 140), s=ob(ph(t, 1.2, 1.5)))
    return im

def s5(t, dur):
    im = bg_server().copy(); d = ImageDraw.Draw(im)
    for cx in (200, 880):
        s = 1.25; box(d, cx - 90*s, 1250 - 360*s, 180*s, 360*s, 80*s, (52, 60, 120))
        for i in range(6):
            y = 1250 - 340*s + i * 54*s
            d.rectangle((cx - 74*s, y, cx + 74*s, y + 38*s), fill=(70, 84, 160))
            for k in range(3):
                lit = random.Random(int(t * 6) + i * 7 + k + cx).random() > 0.45
                d.ellipse((cx + 20*s + k*16*s, y + 12*s, cx + 32*s + k*16*s, y + 24*s), fill=(90, 255, 120) if lit else (40, 90, 60))
    pill(d, 540, 190, 340, 80, 'SERVER', 46, (40, 60, 130), s=ob(ph(t, 0.2, 0.5)))
    blocks = [('HTML', (255, 138, 60), 0.8), ('CSS', (70, 130, 255), 1.6), ('IMG', (70, 190, 110), 2.4)]
    launch = ph(t, 3.4, 4.2)
    for i, (nm, col, tl) in enumerate(blocks):
        if t < tl or t > 3.4 + i * 0.12: continue
        p = ob(ph(t, tl, tl + 0.35)); y = 880 - i * 100 - (1 - p) * 500
        box(d, 540 - 160, y, 320, 90, 44, col, r=10)
        d.text((540, y + 45), nm, font=F(48), fill=(255, 255, 255), anchor='mm')
    shadow(d, 540, 1350, 90, (14, 20, 48))
    ph_up = 0.9 if t < 3.0 else 0.2
    person(d, 540, 1350, 1.15, t, WORK, 'smile' if t < 3.4 else 'cheer', ral=ph_up * (0.5 + 0.5 * math.sin(t * 6)), rar=ph_up * (0.5 - 0.5 * math.sin(t * 6)))
    if t > 3.6:
        for i in range(6):
            q = clamp((t - 3.6 - i * 0.14) / 0.8)
            if q <= 0 or q >= 1: continue
            y = lerp(820, 1820, eo(q)); s = lerp(0.6, 1.5, q); x = 540 + (i - 2.5) * 70 * q
            box(d, x - 24*s, y - 48*s, 48*s, 48*s, 30*s, PAL[i % 5], r=5)
    return im

def s6(t, dur):
    im = bg_dusk().copy(); d = ImageDraw.Draw(im)
    wy = WY
    window(d, WX, wy, WW, 700, 'example.com')
    cx0, cw = WX + 40, WW - 80
    spec = [(0.7, 580, 80, 'hdr'), (1.2, 680, 180, 'hero'), (1.7, 890, 24, 'l1'), (1.85, 930, 24, 'l2'), (2.2, 972, 62, 'btn')]
    for tl, y, h, kind in spec:
        pk = ph(t, tl - 0.5, tl)
        if 0 < pk < 1:
            yy = lerp(1650, y + h/2, eo(pk)); s = lerp(1.6, 0.8, pk)
            box(d, cx0 + cw/2 - 28*s, yy - 56*s, 56*s, 56*s, 32*s, PAL[spec.index((tl, y, h, kind)) % 5], r=5)
        if t < tl: continue
        o = (1 - ob(ph(t, tl, tl + 0.3))) * -130; yy = y + o
        if kind == 'hdr':
            d.rounded_rectangle((cx0, yy, cx0 + cw, yy + h), 16, fill=(80, 120, 255)); d.text((cx0 + 30, yy + h/2), 'My Website', font=F(42), fill=(255, 255, 255), anchor='lm')
        elif kind == 'hero':
            d.rounded_rectangle((cx0, yy, cx0 + cw, yy + h), 16, fill=(255, 190, 90)); d.ellipse((cx0 + cw - 190, yy + 24, cx0 + cw - 90, yy + 124), fill=(255, 240, 150))
            d.polygon([(cx0, yy + h), (cx0 + 200, yy + 60), (cx0 + 420, yy + h)], fill=(90, 170, 100))
            d.polygon([(cx0 + 260, yy + h), (cx0 + 460, yy + 90), (cx0 + 660, yy + h)], fill=(70, 150, 90))
        elif kind == 'l1': d.rounded_rectangle((cx0, yy, cx0 + 560, yy + h), 12, fill=(200, 204, 224))
        elif kind == 'l2': d.rounded_rectangle((cx0, yy, cx0 + 700, yy + h), 12, fill=(200, 204, 224))
        else:
            d.rounded_rectangle((cx0, yy, cx0 + 260, yy + h), 20, fill=(60, 190, 110)); d.text((cx0 + 130, yy + h/2), 'Sign up', font=F(34), fill=(255, 255, 255), anchor='mm')
    done = t > 3.2
    if done:
        s = ob(ph(t, 3.2, 3.55)); pill(d, 540, 250, 520, 96, 'LOADED IN 0.3s', 50, (40, 170, 100), s=s)
        r = random.Random(11)
        for i in range(46):
            x0, sp, c = r.randint(40, 1040), r.uniform(500, 900), PAL[i % 5]
            y = -40 + (t - 3.2) * sp - r.randint(0, 500)
            if 0 < y < H - 300: d.rectangle((x0, y, x0 + 14, y + 22), fill=c)
    shadow(d, 540, 1430, 90, (40, 84, 64))
    person(d, 540, 1430, 1.0, t, PLAYER, 'cheer' if done else 'smile', ral=0.9 if done else 0, rar=0.9 if done else 0)
    return im

SCENES = [s1, s2, s3, s4, s5, s6]
KEY = {'DNS', 'IP', 'packets', 'routers', 'server', 'browser', 'page', 'address'}

def tokens_for(text, evs, dur_speech):
    toks = []
    for m in re.finditer(r"[A-Za-z0-9']+", text):
        toks.append([m.group(), m.start(), evs.get(m.start() + 1)])
    merged = []
    for tk in toks:
        if len(tk[0]) == 1 and tk[0].isupper() and merged and len(merged[-1][0]) >= 1 and merged[-1][0].isupper() and merged[-1][3]:
            merged[-1][0] += tk[0]
        else:
            merged.append([tk[0], tk[1], tk[2], len(tk[0]) == 1 and tk[0].isupper()])
    ts = [m[2] for m in merged]
    for i, v in enumerate(ts):
        if v is None:
            prev = next((ts[j] for j in range(i - 1, -1, -1) if ts[j] is not None), 0.0)
            nxt = next((ts[j] for j in range(i + 1, len(ts)) if ts[j] is not None), dur_speech)
            ts[i] = (prev + nxt) / 2
    return [{'w': m[0], 't': ts[i]} for i, m in enumerate(merged)]

def draw_caption(im, k, t, plan):
    sc = plan[k]; toks = sc['tokens']; off = 0.25
    d = ImageDraw.Draw(im)
    end = off + sc['speech'] + 0.15
    if k == len(plan) - 1 and t > end + 0.2:
        pulse = 1 + 0.05 * math.sin(t * 8)
        pill(d, 540, 1590, 800, 140, 'FOLLOW FOR MORE!', 64, (235, 60, 90), s=ob(ph(t, end + 0.2, end + 0.5)) * pulse)
        return
    cur = None
    for i, tk in enumerate(toks):
        t0 = tk['t'] + off; t1 = toks[i + 1]['t'] + off if i + 1 < len(toks) else end
        if t0 <= t < max(t1, t0 + 0.12): cur = (tk['w'], t0)
    if not cur: return
    w, t0 = cur; age = t - t0
    size = 128 * (1 + 0.25 * max(0, 1 - age / 0.14))
    while d.textlength(w, font=F(size)) > 960: size -= 8
    col = (255, 222, 64) if (w in KEY or w.lower() in KEY) else (255, 255, 255)
    d.text((540, 1590), w, font=F(size), fill=col, anchor='mm', stroke_width=12, stroke_fill=(20, 16, 40))

def cam(im, z):
    if z <= 1.001: return im
    w, h = int(W * z), int(H * z)
    im2 = im.resize((w, h), Image.BILINEAR); l, tp = (w - W) // 2, (h - H) // 2
    return im2.crop((l, tp, l + W, tp + H))

def frame(k, t, plan):
    dur = plan[k]['dur']
    im = SCENES[k](t, dur)
    im = cam(im, 1 + 0.05 * eo(t / dur))
    im.paste((0, 0, 0), (0, 0), shade_mask())
    draw_caption(im, k, t, plan)
    return im

def render_scene(k):
    plan = json.load(open('plan.json'))
    n = int(round(plan[k]['dur'] * FPS))
    tmp = f'scene_{k}.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(k, i / FPS, plan).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.rename(tmp, f'scene_{k}.mp4')
    return k

SPEECH = ["You type a website and hit enter. What happens next?",
          "First, your browser asks D N S, the internet's phonebook, for the address.",
          "D N S replies with an I P address. Think of it as a street number for the server.",
          "Now your request gets chopped into tiny packets, that hop between routers across the world.",
          "The server builds your page, and sends it back the same way.",
          "Your browser snaps the packets together, and boom. The page appears, in under a second."]

def build_plan():
    import kvoice
    plan, start = [], 0.0
    for k, text in enumerate(SPEECH):
        dsp, evmap = kvoice.synth(text, f'voice_{k}.wav')
        toks = tokens_for(text, evmap, dsp)
        dur = 0.25 + dsp + 0.45 + (1.9 if k == len(SPEECH) - 1 else 0)
        plan.append({'text': text, 'speech': dsp, 'tokens': toks, 'dur': dur, 'start': start})
        start += dur
    json.dump(plan, open('plan.json', 'w'), indent=1)
    print([round(p['dur'], 2) for p in plan], round(start, 1))

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'plan': build_plan()
    elif cmd == 'test':
        plan = json.load(open('plan.json'))
        pts = [(0, 2.9), (1, 2.0), (2, 3.3), (3, 3.0), (4, 3.8), (5, 3.6)]
        for k, t in pts: frame(k, t, plan).save(f'test_{k}.png')
        ims = [Image.open(f'test_{k}.png').resize((540, 960)) for k, _ in pts]
        sheet = Image.new('RGB', (540 * 3, 960 * 2))
        for i, im in enumerate(ims): sheet.paste(im, ((i % 3) * 540, (i // 3) * 960))
        sheet.save('sheet.png')
    elif cmd == 'render':
        from multiprocessing import Pool
        with Pool(2) as pool: print(pool.map(render_scene, range(6)))

import math, random, json, os, sys, re, subprocess, wave
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
import render
from render import (W, H, FPS, F, clamp, lerp, eo, ob, ph, sh, vgrad, box, DARK, person, shadow, bubble, pill,
                    window, house, router, server_tower, bg_dusk, bg_library, bg_server, shade_mask, cam,
                    draw_caption, tokens_for, PAL, PLAYER, DNSC, WORK)

render.KEY.update({'api', 'ai', 'gps', 'data', 'cloud', 'password', 'passwords', 'database', 'satellites', 'hackers',
                   'wi', 'fi', 'signal', 'index', 'storage', 'files', 'file', 'apps', 'waves', 'probabilities'})

# ---------- extra characters ----------
WAITER = dict(skin=(240, 200, 160), shirt=(250, 250, 250), pants=(30, 30, 40), hat=('cap', (250, 250, 250)), stripe=(30, 30, 40))
HACKER = dict(skin=(235, 190, 150), shirt=(44, 44, 56), pants=(30, 30, 40), hat=('cap', (30, 30, 36)), stripe=(80, 255, 120))
BLUE = dict(skin=(255, 220, 180), shirt=(70, 130, 255), pants=(60, 60, 90), hat=('hair', (110, 70, 40)), stripe=(255, 255, 255))
PINK = dict(skin=(255, 214, 170), shirt=(235, 90, 140), pants=(70, 60, 100), hat=('hair', (120, 60, 40)), stripe=(255, 230, 240))

# ---------- extra backgrounds ----------
@lru_cache(None)
def bg_sky():
    im = vgrad([(0, (96, 184, 255)), (1250, (200, 236, 255)), (1251, (120, 206, 110)), (H, (70, 160, 80))])
    d = ImageDraw.Draw(im)
    for cx, cy in ((200, 220), (760, 340), (930, 150), (420, 520), (120, 760), (900, 880)):
        for k in range(3):
            d.rounded_rectangle((cx + k * 50 - 60, cy - k % 2 * 24 - 24, cx + k * 50 + 70, cy + 24), 24, fill=(255, 255, 255))
    for i in range(7):
        cx = 60 + i * 190; d.polygon([(cx - 160, 1250), (cx, 1130 + (i % 2) * 50), (cx + 160, 1250)], fill=(96, 186, 96))
    return im

ROOMS = {'office': ((214, 226, 246), (184, 200, 230), (120, 130, 165)),
         'lab': ((206, 244, 236), (170, 222, 212), (88, 128, 130)),
         'cafe': ((252, 222, 176), (238, 196, 146), (150, 100, 66)),
         'warehouse': ((196, 176, 146), (170, 150, 122), (112, 102, 92))}

@lru_cache(None)
def bg_room(kind):
    c0, c1, fl = ROOMS[kind]
    im = vgrad([(0, c0), (1250, c1), (1251, fl), (H, sh(fl, 0.7))])
    d = ImageDraw.Draw(im); r = random.Random(9)
    for yy in range(1290, H, 70): d.line((0, yy, W, yy), fill=sh(fl, 0.82), width=4)
    d.rectangle((0, 1236, W, 1262), fill=sh(fl, 0.9))
    if kind == 'office':
        d.rounded_rectangle((110, 200, 520, 640), 20, fill=(120, 190, 255), outline=(250, 250, 255), width=16)
        d.rounded_rectangle((170, 330, 330, 400), 30, fill=(255, 255, 255))
        d.line((315, 200, 315, 640), fill=(250, 250, 255), width=10)
        for i, c in enumerate(((255, 190, 90), (120, 210, 150))):
            d.rounded_rectangle((650 + i * 200, 240, 820 + i * 200, 420), 14, fill=(250, 250, 255), outline=(150, 160, 190), width=6)
            d.rectangle((676 + i * 200, 280, 794 + i * 200, 394), fill=c)
    elif kind == 'lab':
        for i in range(3):
            d.rounded_rectangle((90 + i * 330, 230, 330 + i * 330, 470), 14, fill=(250, 255, 255), outline=(120, 170, 170), width=6)
            for k in range(5): d.rectangle((120 + i * 330, 430 - k * 36 - (k * 29 * (i + 1)) % 50, 140 + i * 330, 430), fill=(60, 160, 140))
    elif kind == 'cafe':
        for x in (200, 540, 880):
            d.line((x, 0, x, 200), fill=(90, 60, 40), width=6); d.ellipse((x - 70, 190, x + 70, 290), fill=(255, 226, 150))
        d.rounded_rectangle((300, 420, 780, 760), 20, fill=(54, 40, 34), outline=(150, 100, 66), width=12)
        d.text((540, 480), 'TODAY', font=F(60), fill=(250, 240, 220), anchor='mm')
        for i in range(3): d.line((360, 560 + i * 60, 720, 560 + i * 60), fill=(220, 210, 190), width=6)
    elif kind == 'warehouse':
        for y in (420, 760, 1100):
            d.rectangle((0, y, W, y + 26), fill=(120, 84, 52))
            x = 20
            while x < W:
                bw, bh = r.randint(110, 170), r.randint(120, 200)
                d.rectangle((x, y - bh, x + bw, y), fill=sh((200, 150, 90), r.uniform(0.8, 1.1))); d.rectangle((x, y - bh, x + bw, y - bh + 14), fill=(150, 108, 66))
                x += bw + r.randint(10, 40)
    return im

@lru_cache(None)
def bg_space():
    im = vgrad([(0, (6, 8, 30)), (1400, (18, 22, 70)), (H, (18, 22, 70))])
    d = ImageDraw.Draw(im); r = random.Random(4)
    for _ in range(170):
        x, y, rr = r.randint(0, W), r.randint(0, 1400), r.choice([2, 2, 3, 4]); d.ellipse((x, y, x + rr, y + rr), fill=(255, 244, 220))
    d.ellipse((-760, 1190, 1840, 3800), fill=(80, 150, 240))
    d.ellipse((-700, 1250, 1780, 3700), fill=(30, 90, 170))
    for x, y, w, h in ((100, 1400, 300, 120), (560, 1330, 260, 90), (780, 1520, 240, 140), (260, 1640, 340, 150), (620, 1780, 300, 100)):
        d.ellipse((x, y, x + w, y + h), fill=(70, 160, 90))
    return im

BG = {'dusk': bg_dusk, 'library': bg_library, 'server': bg_server, 'sky': bg_sky, 'space': bg_space,
      'office': lambda: bg_room('office'), 'lab': lambda: bg_room('lab'), 'cafe': lambda: bg_room('cafe'), 'warehouse': lambda: bg_room('warehouse')}
SH = {'dusk': (40, 84, 64), 'library': (96, 62, 40), 'server': (14, 20, 48), 'sky': (60, 140, 64), 'space': (20, 60, 120),
      'office': (96, 106, 140), 'lab': (62, 100, 100), 'cafe': (110, 74, 50), 'warehouse': (84, 76, 68)}

# ---------- icons ----------
def sw(s, v): return max(2, int(v * s))
def ic_wifi(d, x, y, s, col, t, e):
    cx, cy = x, y + 70 * s
    for r in (60, 115, 170): d.arc((cx - r*s, cy - r*s, cx + r*s, cy + r*s), 228, 312, fill=col, width=sw(s, 20))
    d.ellipse((cx - 16*s, cy - 16*s, cx + 16*s, cy + 16*s), fill=col)
def ic_waves(d, x, y, s, col, t, e):
    for r in (50, 100, 150): d.arc((x - r*s, y - r*s, x + r*s, y + r*s), -48, 48, fill=col, width=sw(s, 18))
    d.ellipse((x - 14*s, y - 14*s, x + 14*s, y + 14*s), fill=col)
def ic_lock(d, x, y, s, col, t, e):
    sc = (200, 205, 225)
    d.arc((x - 50*s, y - 120*s, x + 50*s, y - 20*s), 180, 360, fill=sc, width=sw(s, 24))
    d.line((x - 50*s, y - 70*s, x - 50*s, y - 10*s), fill=sc, width=sw(s, 24)); d.line((x + 50*s, y - 70*s, x + 50*s, y - 10*s), fill=sc, width=sw(s, 24))
    d.rounded_rectangle((x - 75*s, y - 20*s, x + 75*s, y + 110*s), int(20*s), fill=col)
    d.ellipse((x - 14*s, y + 20*s, x + 14*s, y + 48*s), fill=DARK); d.rectangle((x - 6*s, y + 40*s, x + 6*s, y + 80*s), fill=DARK)
def ic_cloud(d, x, y, s, col, t, e):
    for ox, oy, c in ((10, 12, sh(col, 0.78)), (0, 0, col)):
        d.rounded_rectangle((x - 130*s + ox*s, y - 10*s + oy*s, x + 130*s + ox*s, y + 70*s + oy*s), int(40*s), fill=c)
        d.ellipse((x - 95*s + ox*s, y - 70*s + oy*s, x + 5*s + ox*s, y + 30*s + oy*s), fill=c)
        d.ellipse((x - 30*s + ox*s, y - 110*s + oy*s, x + 90*s + ox*s, y + 10*s + oy*s), fill=c)
        d.ellipse((x + 30*s + ox*s, y - 60*s + oy*s, x + 120*s + ox*s, y + 30*s + oy*s), fill=c)
def ic_db(d, x, y, s, col, t, e):
    for i in (2, 1, 0):
        yy = y - 110*s + i * 80*s
        d.rectangle((x - 95*s, yy + 25*s, x + 95*s, yy + 80*s), fill=col)
        d.ellipse((x - 95*s, yy + 55*s, x + 95*s, yy + 105*s), fill=col)
        d.ellipse((x - 95*s, yy, x + 95*s, yy + 50*s), fill=sh(col, 1.25))
def ic_phone(d, x, y, s, col, t, e):
    d.rounded_rectangle((x - 72*s, y - 135*s, x + 72*s, y + 135*s), int(26*s), fill=(36, 40, 66))
    d.rounded_rectangle((x - 60*s, y - 115*s, x + 60*s, y + 112*s), int(14*s), fill=col)
    for i in range(3):
        for j in range(3):
            d.rounded_rectangle((x - 48*s + j * 40*s, y - 92*s + i * 40*s, x - 18*s + j * 40*s, y - 62*s + i * 40*s), int(7*s), fill=PAL[(i * 3 + j) % 5])
    d.rounded_rectangle((x - 22*s, y - 128*s, x + 22*s, y - 116*s), int(5*s), fill=(20, 22, 40))
def ic_pin(d, x, y, s, col, t, e):
    d.polygon([(x - 52*s, y - 34*s), (x + 52*s, y - 34*s), (x, y + 95*s)], fill=col)
    d.ellipse((x - 62*s, y - 120*s, x + 62*s, y + 4*s), fill=col)
    d.ellipse((x - 24*s, y - 82*s, x + 24*s, y - 34*s), fill=(255, 255, 255))
def ic_trash(d, x, y, s, col, t, e):
    d.rounded_rectangle((x - 25*s, y - 112*s, x + 25*s, y - 86*s), int(8*s), fill=sh(col, 0.8))
    d.rounded_rectangle((x - 85*s, y - 92*s, x + 85*s, y - 62*s), int(10*s), fill=sh(col, 0.8))
    d.polygon([(x - 68*s, y - 62*s), (x + 68*s, y - 62*s), (x + 52*s, y + 100*s), (x - 52*s, y + 100*s)], fill=col)
    for k in (-1, 0, 1): d.line((x + k * 26*s, y - 40*s, x + k * 20*s, y + 76*s), fill=sh(col, 0.7), width=sw(s, 8))
def ic_file(d, x, y, s, col, t, e):
    d.polygon([(x - 70*s, y - 100*s), (x + 30*s, y - 100*s), (x + 70*s, y - 60*s), (x + 70*s, y + 100*s), (x - 70*s, y + 100*s)], fill=(255, 255, 255), outline=(150, 155, 185))
    d.polygon([(x + 30*s, y - 100*s), (x + 30*s, y - 60*s), (x + 70*s, y - 60*s)], fill=(205, 210, 235))
    for i in range(4): d.rectangle((x - 46*s, y - 30*s + i * 26*s, x + 46*s, y - 18*s + i * 26*s), fill=col if i == 0 else (200, 205, 225))
def ic_robot(d, x, y, s, col, t, e):
    d.line((x, y - 70*s, x, y - 130*s), fill=(70, 76, 120), width=sw(s, 10)); d.ellipse((x - 16*s, y - 152*s, x + 16*s, y - 120*s), fill=(255, 90, 90))
    box(d, x - 70*s, y + 80*s, 140*s, 100*s, 40*s, sh(col, 0.9), r=int(14*s))
    box(d, x - 100*s, y - 70*s, 200*s, 150*s, 50*s, col, r=int(26*s))
    box(d, x - 124*s, y - 20*s, 24*s, 50*s, 20*s, sh(col, 0.8)); box(d, x + 100*s, y - 20*s, 24*s, 50*s, 20*s, sh(col, 0.8))
    d.rounded_rectangle((x - 80*s, y - 48*s, x + 80*s, y + 36*s), int(16*s), fill=(24, 28, 56))
    blink = (t % 3.0) > 2.9
    for sx in (-1, 1):
        if blink: d.line((x + sx*38*s - 16*s, y - 8*s, x + sx*38*s + 16*s, y - 8*s), fill=(90, 255, 230), width=sw(s, 6))
        else: d.ellipse((x + sx*38*s - 16*s, y - 24*s, x + sx*38*s + 16*s, y + 8*s), fill=(90, 255, 230))
    d.line((x - 30*s, y + 22*s, x + 30*s, y + 22*s), fill=(90, 255, 230), width=sw(s, 6))
def ic_key(d, x, y, s, col, t, e):
    d.ellipse((x - 100*s, y - 50*s, x - 20*s, y + 30*s), outline=col, width=sw(s, 18))
    d.rectangle((x - 20*s, y - 14*s, x + 110*s, y + 6*s), fill=col)
    d.rectangle((x + 66*s, y + 6*s, x + 84*s, y + 38*s), fill=col); d.rectangle((x + 96*s, y + 6*s, x + 112*s, y + 30*s), fill=col)
def ic_sat(d, x, y, s, col, t, e):
    for sx in (-1, 1):
        for k in range(3):
            xx = x + sx * (70 + k * 50) * s
            d.rectangle((xx - 22*s, y - 45*s, xx + 22*s, y + 45*s), fill=(70, 130, 230), outline=(180, 210, 255))
    box(d, x - 45*s, y - 45*s, 90*s, 90*s, 36*s, col)
    d.line((x, y - 45*s, x, y - 85*s), fill=(220, 220, 240), width=sw(s, 6)); d.ellipse((x - 12*s, y - 100*s, x + 12*s, y - 76*s), fill=(255, 90, 90))
def ic_gear(d, x, y, s, col, t, e):
    rot = t * 1.2
    for a in range(8):
        ang = rot + a * math.pi / 4; pts = []
        for dx, dy in ((-18, -100), (18, -100), (18, -60), (-18, -60)):
            pts.append((x + (dx * math.cos(ang) - dy * math.sin(ang)) * s, y + (dx * math.sin(ang) + dy * math.cos(ang)) * s))
        d.polygon(pts, fill=col)
    d.ellipse((x - 78*s, y - 78*s, x + 78*s, y + 78*s), fill=col); d.ellipse((x - 34*s, y - 34*s, x + 34*s, y + 34*s), fill=(30, 34, 60))
def ic_batt(d, x, y, s, col, t, e):
    lvl = lerp(0.9, 0.12, ph(t, e['_t0'], e['_t0'] + 3.5))
    d.rounded_rectangle((x - 110*s, y - 60*s, x + 110*s, y + 60*s), int(16*s), outline=col, width=sw(s, 10))
    d.rectangle((x + 114*s, y - 22*s, x + 134*s, y + 22*s), fill=col)
    d.rounded_rectangle((x - 98*s, y - 48*s, x - 98*s + 196*s * lvl, y + 48*s), int(8*s), fill=(90, 220, 120) if lvl > 0.4 else (255, 90, 90))
def ic_mag(d, x, y, s, col, t, e):
    d.line((x + 36*s, y + 16*s, x + 100*s, y + 90*s), fill=col, width=sw(s, 24))
    d.ellipse((x - 70*s, y - 90*s, x + 50*s, y + 30*s), fill=(230, 244, 255), outline=col, width=sw(s, 16))
def ic_check(d, x, y, s, col, t, e):
    d.ellipse((x - 70*s, y - 70*s, x + 70*s, y + 70*s), fill=(60, 200, 110))
    d.line([(x - 34*s, y + 2*s), (x - 8*s, y + 30*s), (x + 38*s, y - 26*s)], fill=(255, 255, 255), width=sw(s, 16), joint='curve')
def ic_cross(d, x, y, s, col, t, e):
    d.ellipse((x - 70*s, y - 70*s, x + 70*s, y + 70*s), fill=(235, 70, 90))
    d.line((x - 30*s, y - 30*s, x + 30*s, y + 30*s), fill=(255, 255, 255), width=sw(s, 16)); d.line((x - 30*s, y + 30*s, x + 30*s, y - 30*s), fill=(255, 255, 255), width=sw(s, 16))
def ic_chip(d, x, y, s, col, t, e):
    for i in range(4):
        d.rectangle((x - 96*s, y - 52*s + i * 34*s, x - 66*s, y - 40*s + i * 34*s), fill=(200, 200, 215)); d.rectangle((x + 66*s, y - 52*s + i * 34*s, x + 96*s, y - 40*s + i * 34*s), fill=(200, 200, 215))
    box(d, x - 70*s, y - 70*s, 140*s, 140*s, 30*s, col, r=int(14*s))
    d.text((x, y), e.get('label', 'CPU'), font=F(44 * s), fill=(255, 255, 255), anchor='mm')
def ic_laptop(d, x, y, s, col, t, e):
    d.rounded_rectangle((x - 120*s, y - 100*s, x + 120*s, y + 50*s), int(14*s), fill=(40, 44, 70))
    d.rectangle((x - 104*s, y - 84*s, x + 104*s, y + 36*s), fill=(14, 24, 30))
    for i in range(4): d.rectangle((x - 90*s, y - 70*s + i * 26*s, x - 90*s + (60 + (i * 37) % 80) * s, y - 58*s + i * 26*s), fill=(70, 255, 130))
    box(d, x - 150*s, y + 50*s, 300*s, 22*s, 30*s, col, r=int(8*s))
def ic_map(d, x, y, s, col, t, e):
    d.rounded_rectangle((x - 72*s, y - 135*s, x + 72*s, y + 135*s), int(26*s), fill=(36, 40, 66))
    d.rounded_rectangle((x - 60*s, y - 115*s, x + 60*s, y + 112*s), int(14*s), fill=col)
    d.polygon([(x - 60*s, y + 40*s), (x - 10*s, y + 10*s), (x + 60*s, y + 50*s), (x + 60*s, y + 70*s), (x - 10*s, y + 40*s), (x - 60*s, y + 70*s)], fill=(120, 190, 255))
    d.line((x - 60*s, y - 60*s, x + 60*s, y - 20*s), fill=(255, 255, 255), width=sw(s, 12)); d.line((x - 10*s, y - 115*s, x + 20*s, y + 20*s), fill=(255, 255, 255), width=sw(s, 12))
ICONS = {'map': (ic_map, (205, 232, 200)), 'wifi': (ic_wifi, (255, 255, 255)), 'waves': (ic_waves, (255, 255, 255)), 'lock': (ic_lock, (255, 200, 60)), 'cloud': (ic_cloud, (255, 255, 255)),
         'db': (ic_db, (90, 150, 255)), 'phone': (ic_phone, (120, 200, 255)), 'pin': (ic_pin, (255, 80, 90)), 'trash': (ic_trash, (150, 160, 190)),
         'file': (ic_file, (255, 140, 60)), 'robot': (ic_robot, (130, 170, 255)), 'key': (ic_key, (255, 210, 60)), 'sat': (ic_sat, (220, 220, 240)),
         'gear': (ic_gear, (190, 200, 230)), 'batt': (ic_batt, (255, 255, 255)), 'mag': (ic_mag, (255, 210, 60)), 'check': (ic_check, None),
         'cross': (ic_cross, None), 'chip': (ic_chip, (70, 170, 120)), 'laptop': (ic_laptop, (190, 196, 220))}

# ---------- element helpers (used by vids.py) ----------
def ch(cfg, x, gy=1400, s=1.0, expr='smile', seq=(), t0=0, to=None): return dict(k='char', cfg=cfg, x=x, gy=gy, s=s, expr=expr, seq=list(seq), t0=t0, to=to)
def bub(x, y, w, h, text, t0, fs=46, tailx=0, t1=None): return dict(k='bub', x=x, y=y, w=w, h=h, text=text, t0=t0, fs=fs, tailx=tailx, **({'t1': t1} if t1 else {}))
def blk(label, col, x, y, t0=0, w=240, h=90, dep=40, fs=44, to=None, t1=None, hop=0): return dict(k='blk', label=label, col=col, x=x, y=y, w=w, h=h, dep=dep, fs=fs, t0=t0, to=to, hop=hop, **({'t1': t1} if t1 else {}))
def pil(x, y, w, h, text, fill, t0=0, fs=40, tc=(255, 255, 255), t1=None, to=None): return dict(k='pil', x=x, y=y, w=w, h=h, text=text, fill=fill, t0=t0, fs=fs, tc=tc, to=to, **({'t1': t1} if t1 else {}))
def ico(name, x, y, t0=0, s=1.0, col=None, to=None, t1=None, shake=None): return dict(k='ico', name=name, x=x, y=y, s=s, col=col, t0=t0, to=to, shake=shake, **({'t1': t1} if t1 else {}))
def arr(x0, y0, x1, y1, t0=0, col=(255, 222, 64), w=16, t1=None): return dict(k='arr', x0=x0, y0=y0, x1=x1, y1=y1, col=col, w=w, t0=t0, **({'t1': t1} if t1 else {}))
def txt(x, y, text, t0=0, fs=90, col=(255, 255, 255)): return dict(k='txt', x=x, y=y, text=text, fs=fs, col=col, t0=t0)
def prop(name, x, y, t0=0, s=1.0): return dict(k='prop', name=name, x=x, y=y, s=s, t0=t0)
def ring(x, y, r, t0=0, col=(255, 222, 64)): return dict(k='ring', x=x, y=y, r=r, col=col, t0=t0)
def bar(x, y, w, h, col, t0=0, dur=3.0, fill=0.95): return dict(k='bar', x=x, y=y, w=w, h=h, col=col, t0=t0, dur=dur, fill=fill)
def win(x, y, w, h, addr='', t0=0): return dict(k='win', x=x, y=y, w=w, h=h, addr=addr, t0=t0)

# ---------- time resolution ----------
def make_P(pk):
    toks = pk['tokens']
    def P(v):
        if v is None: return None
        if isinstance(v, (int, float)): return float(v)
        m = re.match(r"on:([A-Za-z0-9']+)([+-][0-9.]+)?$", v)
        w = m.group(1).lower(); off = float(m.group(2) or 0)
        for tk in toks:
            if tk['w'].lower() == w: return tk['t'] + 0.25 + off
        print('MISSING word', v, '|', pk['text'][:40]); return 0.5 + off
    return P

def prepare(spec, P):
    out = []
    for e in spec['els']:
        e2 = dict(e); e2['_t0'] = P(e.get('t0', 0))
        if 't1' in e: e2['_t1'] = P(e['t1'])
        if e.get('to'):
            to = e['to']
            e2['_to'] = (to[0], to[1], P(to[2]), to[3]) if e['k'] != 'char' else (to[0], P(to[1]), to[2])
        if e['k'] == 'char':
            e2['_seq'] = [(P(s[0]), s[1], s[2], s[3]) for s in e['seq']]
        out.append(e2)
    return out

def pos(e, t):
    x, y = e['x'], e['y']
    if '_to' in e:
        tx, ty, ts, du = e['_to']; p = eo(ph(t, ts, ts + du))
        x = lerp(x, tx, p); y = lerp(y, ty, p)
        if e.get('hop') and 0 < p < 1: y -= abs(math.sin(p * math.pi * 3)) * e['hop']
    return x, y

def draw_el(d, e, t, shcol):
    k = e['k']; t0 = e['_t0']
    if t < t0 or ('_t1' in e and t >= e['_t1']): return
    if k == 'char':
        cur, rl, rr = e['expr'], 0, 0
        for (ts, ex, a, b) in e['_seq']:
            if t >= ts: cur, rl, rr = ex, a, b
        x, walk = e['x'], 0
        if '_to' in e:
            tx, ts, du = e['_to']; p = eo(ph(t, ts, ts + du)); x = lerp(e['x'], tx, p); walk = 1 if 0 < p < 1 else 0
        shadow(d, x, e['gy'], 85 * e['s'], shcol)
        person(d, x, e['gy'], e['s'], t, e['cfg'], cur, rl, rr, walk)
    elif k == 'bub':
        bubble(d, e['x'], e['y'], e['w'], e['h'], e['text'], e['fs'], ph(t, t0, t0 + 0.35), e['tailx'])
    elif k == 'blk':
        x, y = pos(e, t); p = ob(ph(t, t0, t0 + 0.4)); yy = y - (1 - p) * 500
        box(d, x - e['w'] / 2, yy, e['w'], e['h'], e['dep'], e['col'], r=10)
        if e['label']: d.text((x, yy + e['h'] / 2), e['label'], font=F(e['fs']), fill=(255, 255, 255), anchor='mm')
    elif k == 'pil':
        x, y = pos(e, t)
        pill(d, x, y, min(1010, e['w'] * 1.15), e['h'] * 1.2, e['text'], e['fs'] * 1.22, e['fill'], e['tc'], s=ob(ph(t, t0, t0 + 0.35)))
    elif k == 'ico':
        x, y = pos(e, t); s = e['s'] * ob(ph(t, t0, t0 + 0.4))
        if s < 0.05: return
        if e.get('shake') is not None and t > e['_shake']: x += math.sin(t * 45) * 7
        fn, dc = ICONS[e['name']]
        fn(d, x, y, s, e['col'] or dc, t, e)
    elif k == 'arr':
        p = eo(ph(t, t0, t0 + 0.4)); x0, y0, x1, y1 = e['x0'], e['y0'], e['x1'], e['y1']
        ex, ey = lerp(x0, x1, p), lerp(y0, y1, p); ang = math.atan2(y1 - y0, x1 - x0); c, s_ = math.cos(ang), math.sin(ang)
        d.line((x0, y0, ex - 24 * c, ey - 24 * s_), fill=e['col'], width=e['w'])
        d.polygon([(ex, ey), (ex - 46 * c + 26 * s_, ey - 46 * s_ - 26 * c), (ex - 46 * c - 26 * s_, ey - 46 * s_ + 26 * c)], fill=e['col'])
    elif k == 'txt':
        s = ob(ph(t, t0, t0 + 0.35))
        if s > 0.05: d.text((e['x'], e['y']), e['text'], font=F(e['fs'] * s), fill=e['col'], anchor='mm', stroke_width=8, stroke_fill=DARK)
    elif k == 'prop':
        s = e['s'] * ob(ph(t, t0, t0 + 0.4))
        if s < 0.05: return
        n = e['name']
        if n == 'house': house(d, e['x'], e['y'], s)
        elif n == 'router': router(d, e['x'], e['y'], s * 1.3, int(t * 3) % 2 == 0)
        elif n == 'server': server_tower(d, e['x'], e['y'], s, t)
        elif n == 'crate': box(d, e['x'] - 60 * s, e['y'] - 100 * s, 120 * s, 100 * s, 50 * s, (200, 150, 90), r=4)
    elif k == 'ring':
        r = e['r'] * ob(ph(t, t0, t0 + 0.6))
        if r > 4: d.ellipse((e['x'] - r, e['y'] - r, e['x'] + r, e['y'] + r), outline=e['col'], width=8)
    elif k == 'bar':
        d.rounded_rectangle((e['x'] - e['w'] / 2, e['y'] - e['h'] / 2, e['x'] + e['w'] / 2, e['y'] + e['h'] / 2), e['h'] / 2, fill=(70, 76, 110))
        fw = (e['w'] - 12) * e['fill'] * eo(ph(t, t0, t0 + e['dur']))
        if fw > e['h'] - 12: d.rounded_rectangle((e['x'] - e['w'] / 2 + 6, e['y'] - e['h'] / 2 + 6, e['x'] - e['w'] / 2 + 6 + fw, e['y'] + e['h'] / 2 - 6), (e['h'] - 12) / 2, fill=e['col'])
    elif k == 'win':
        window(d, e['x'], e['y'] + (1 - ob(ph(t, t0, t0 + 0.5))) * -500, e['w'], e['h'], e['addr'])

def frame(spec, els, pk_plan, k, t):
    plan_k = pk_plan[k]; dur = plan_k['dur']
    im = BG[spec['bg']]().copy(); d = ImageDraw.Draw(im); shcol = SH[spec['bg']]
    for e in els: draw_el(d, e, t, shcol)
    im = cam(im, 1 + 0.05 * eo(t / dur))
    im.paste((0, 0, 0), (0, 0), shade_mask())
    draw_caption(im, k, t, pk_plan)
    return im

def render_scene(args):
    out, k = args
    import vids
    v = next(x for x in vids.VIDEOS if x['slug'] == out)
    plan = json.load(open(f'out/{out}/plan.json')); P = make_P(plan[k])
    spec = v['scenes'][k]
    els = prepare(spec, P)
    for e in els:
        if e['k'] == 'ico' and e.get('shake') is not None: e['_shake'] = P(e['shake'])
    n = int(round(plan[k]['dur'] * FPS)); tmp = f'out/{out}/scene_{k}.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(frame(spec, els, plan, k, i / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.rename(tmp, f'out/{out}/scene_{k}.mp4')
    return (out, k)

def build_plan(v):
    import kvoice
    os.makedirs(f"out/{v['slug']}", exist_ok=True)
    plan, start = [], 0.0
    for k, text in enumerate(v['speech']):
        dsp, evmap = kvoice.synth(text, f"out/{v['slug']}/voice_{k}.wav")
        toks = tokens_for(text, evmap, dsp)
        dur = 0.25 + dsp + 0.2 + (1.9 if k == len(v['speech']) - 1 else 0)
        plan.append({'text': text, 'speech': dsp, 'tokens': toks, 'dur': dur, 'start': start}); start += dur
    json.dump(plan, open(f"out/{v['slug']}/plan.json", 'w'), indent=1)
    return plan

def build_audio(v, idx):
    slug = v['slug']; plan = json.load(open(f'out/{slug}/plan.json')); SR = 44100
    total = plan[-1]['start'] + plan[-1]['dur']; n = int(total * SR) + SR
    voice = np.zeros(n); music = np.zeros(n); sfx = np.zeros(n)
    for k, sc in enumerate(plan):
        w = wave.open(f'out/{slug}/voice_{k}.wav'); sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
        i0 = int((sc['start'] + 0.25) * SR); voice[i0:i0 + len(a)] += a[:max(0, n - i0)]
    def tone(f, dur, kind='tri', decay=6):
        t = np.arange(int(dur * SR)) / SR; ph_ = 2 * np.pi * f * t
        w = (2 / np.pi) * np.arcsin(np.sin(ph_)) if kind == 'tri' else np.sin(ph_)
        return w * np.exp(-t * decay)
    def put(buf, i, x, g):
        i = int(i * SR)
        if i < 0 or i >= len(buf): return
        x = x[:len(buf) - i]; buf[i:i + len(x)] += x * g
    bpm = [104, 96, 112, 100, 108, 92, 116, 98, 104, 110][idx % 10]; step = 60 / bpm / 2
    progs = [[(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)],
             [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)],
             [(174.6, 220.0, 261.6), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (261.6, 329.6, 392.0)]]
    prog = progs[idx % 3]; pats = [[0, 1, 2, 1], [0, 2, 1, 2], [2, 1, 0, 1]]; pat = pats[idx % 3]
    for i in range(int(total / step)):
        ch_ = prog[(i // 8) % 4]
        put(music, i * step, tone(ch_[pat[i % 4]] * 2, 0.4, 'tri', 7), 0.5)
        if i % 8 == 0: put(music, i * step, tone(ch_[0] / 2, 1.6, 'sin', 2.2), 0.8)
    for k, sc in enumerate(plan):
        P = make_P(sc); t0s = [sc['start'] + 0.04]
        for e in v['scenes'][k]['els']:
            if e['k'] in ('bub', 'ico', 'blk', 'pil', 'txt', 'prop') and e.get('t0', 0) not in (0, 0.0):
                t0s.append(sc['start'] + P(e['t0']))
        last = -1
        for tt in sorted(t0s):
            if tt - last < 0.12: continue
            last = tt; tt_ = np.arange(int(0.1 * SR)) / SR
            f0 = 420 + (hash((k, round(tt, 1))) % 5) * 70
            put(sfx, tt, np.sin(2 * np.pi * (f0 * tt_ + 1600 * tt_ * tt_)) * np.exp(-tt_ * 20), 0.3)
    put(sfx, plan[-1]['start'] + plan[-1]['dur'] - 1.8, tone(1046.5, 0.8, 'sin', 5) + tone(1568, 0.8, 'sin', 4), 0.3)
    mix = voice + music * 0.07 + sfx * 0.35
    mix = mix / max(1.0, np.abs(mix).max() / 0.92)
    with wave.open(f'out/{slug}/audio.wav', 'wb') as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
    return total

def assemble(v, num):
    slug = v['slug']; n = len(v['speech'])
    open(f'out/{slug}/list.txt', 'w').write(''.join(f"file 'scene_{k}.mp4'\n" for k in range(n)))
    os.makedirs('../videos', exist_ok=True)
    name = f"../videos/{slug}.mp4"
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'out/{slug}/list.txt', '-c', 'copy', f'out/{slug}/joined.mp4'])
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', f'out/{slug}/joined.mp4', '-i', f'out/{slug}/audio.wav', '-map', '0:v', '-map', '1:a',
                           '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', f'out/{slug}/final.tmp.mp4'])
    os.replace(f'out/{slug}/final.tmp.mp4', name); return name

def test_sheet(slugs, fname):
    import vids
    ims = []
    for v in vids.VIDEOS:
        if v['slug'] not in slugs: continue
        plan = json.load(open(f"out/{v['slug']}/plan.json"))
        for k, spec in enumerate(v['scenes']):
            P = make_P(plan[k]); els = prepare(spec, P)
            for e in els:
                if e['k'] == 'ico' and e.get('shake') is not None: e['_shake'] = P(e['shake'])
            t = plan[k]['dur'] * 0.72
            ims.append(frame(spec, els, plan, k, t).resize((324, 576)))
    cols = 5; rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (324 * cols, 576 * rows))
    for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 324, (i // cols) * 576))
    sheet.save(fname); print(fname)

if __name__ == '__main__':
    import vids
    cmd = sys.argv[1]; slugs = sys.argv[2:]
    todo = [(i + 2, v) for i, v in enumerate(vids.VIDEOS) if not slugs or v['slug'] in slugs]
    if cmd == 'plan':
        for _, v in todo: build_plan(v); print('planned', v['slug'])
    elif cmd == 'sheet': test_sheet([v['slug'] for _, v in todo], 'out/sheet_' + '_'.join(s for s in slugs) + '.png')
    elif cmd == 'render':
        from multiprocessing import Pool
        tasks = [(v['slug'], k) for _, v in todo for k in range(len(v['speech']))]
        with Pool(2) as pool:
            for r in pool.imap_unordered(render_scene, tasks): pass
        for i, v in todo:
            build_audio(v, i); print(assemble(v, i))

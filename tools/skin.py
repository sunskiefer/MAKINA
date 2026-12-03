#!/usr/bin/env python3
"""Build the three pages of MAKINA's skin from the panel's objects (tools/panel_src.py: the pictures and places of the
panel editor, as the user arranged them), into the skin mpc-vst-plugins made from layout.conf (tabs and Q-Links only).

    python3 tools/skin.py "<skin dir>/Plugin Skins"

For each page:
  - the background: brushed silver, every object at the place and size of the user's layout; a key unlit, a knob as
    its ticks, a fader as its slot, a name box or screen that changes as an empty window; the knobs' and keys' shade
    cast as in the editor (the SHADE setting saved with the layout: angle, length, softness, darkness);
  - knobs: filmstrips of the knob turning in place from the first tick to the last (-135..+135 degrees). Up to 126 px:
    128 square frames, numFrames 127 (the framework's rule); larger knobs: as many frames of their own size as fit in
    16384 px of strip, numFrames = the count (the stock layout the framework's notes describe);
  - faders: filmstrips of the cap along the slot (frames of the fader's own size, numFrames = their count);
  - keys: two pictures each, unlit and lit;
  - name boxes that follow a machine: one picture per machine (MPC's IndexedEnabling on the machine parameter);
  - the display: one picture per character; the selectors (TRACK, the machine): filmstrips of their texts;
  - the sound's name and the status line: MPC's own text.
Also writes layout/MAKINA_layout_final.json (id, type, x, y, w, h, parameter) and layout/overlay_<page>.png (every
object's box and id). Every control's definition in TUI.json is written here; the generated ones are removed."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel_src as S  # noqa: E402
import pages as PG  # noqa: E402
import gen_params  # noqa: E402
import knob_inv  # noqa: E402

ROOT = S.ROOT
W, H = 1280, 628
RED = (0xd4, 0x29, 0x2c)
BOX_FILL, BOX_LINE = (10, 6, 6, 255), (0x8a, 0x1c, 0x1e, 255)
SPAN = 135                      # degrees each side of 12 o'clock: the first and the last tick
KNOB_FRAMES = 128
KNOB_MAX = 126
NFX = 7                         # the FX window's selector: the seven effects
MAX_STRIP = 12288               # px: fader strips
SS = 3
R = lambda v: int(math.floor(v + 0.5))


# ------------------------------------------------------------------------------------------------ pictures
class Spy(S.L):
    """the panel's drawing layer, remembering what a name box or screen was drawn with and able to light a key"""
    def __init__(s, lit=None):
        super().__init__()
        s.lit = lit
        s.rec = None

    def button(s, cx, cy, w, h, lit=False, label=None, fs=20):
        return super().button(cx, cy, w, h, lit if s.lit is None else s.lit, label, fs)

    def box(s, cx, cy, w, h, text='', fs=22, font='Michroma-Regular.ttf'):
        s.rec = dict(fs=fs, font=font, text=text)
        return super().box(cx, cy, w, h, text, fs, font)


def redraw(o, lit=None):
    """the object's picture drawn again (a key lit or unlit), in the same frame as its first picture"""
    l = Spy(lit)
    o['_fn'](l)
    return l.img.crop(o['_bb'])


def box_info(o):
    l = Spy()
    o['_fn'](l)
    return l.rec


def box_pic(o, text, fs=None, font=None, align='c', part=None):
    """a name box or screen of the object's own size with another text (a long word is condensed, never made smaller).
    part (x0, x1) as fractions of the width: the text sits inside that part (align l / r / c)"""
    info = box_info(o) or dict(fs=14, font='Michroma-Regular.ttf')
    sw, sh = o['_im'].size
    big = Image.new('RGBA', (sw * SS, sh * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle((0, 0, sw * SS - 1, sh * SS - 1), 5 * SS, fill=BOX_FILL, outline=BOX_LINE, width=2 * SS)
    if text:
        f = S.F((fs or info['fs']) * SS, font or info['font'])
        l_, t_, r_, b_ = d.textbbox((0, 0), text, font=f)
        tw, th = r_ - l_, b_ - t_
        x0, x1 = (part or (0, 1))
        room = int((x1 - x0) * sw * SS) - (8 if part else 12) * SS
        layer = Image.new('RGBA', (tw + 4, sh * SS), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((2 - l_, (sh * SS - th) / 2 - t_), text, font=f, fill=RED + (255,))
        if tw > room:
            layer = layer.resize((max(1, room), sh * SS), Image.LANCZOS)
        lw = layer.size[0]
        left = x0 * sw * SS + (4 if part else 6) * SS
        px = left if align == 'l' else left + room - lw if align == 'r' else left + (room - lw) / 2
        big.alpha_composite(layer, (int(px), 0))
    return big.resize((sw, sh), Image.LANCZOS)


def scaled(im, o):
    return im if im.size == (o['w'], o['h']) else im.resize((o['w'], o['h']), Image.LANCZOS)


def paste_clip(dst, im, x, y):
    dst.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def shade(dst, im, o):
    """the shade the editor casts under a knob or a key (CSS drop-shadow: the picture's shape, moved and blurred)"""
    sh = S.SHADE
    b = o['w'] * 0.62 if o['type'] == 'knob' else min(o['w'], o['h']) * 0.9
    Ln = b * sh['l'] / 100.0
    dx, dy = math.sin(math.radians(sh['a'])) * Ln, math.cos(math.radians(sh['a'])) * Ln
    sig = b * sh['s'] / 100.0 / 2.0                     # a drop-shadow's blur radius is twice the Gaussian's deviation
    pad = int(3 * sig + abs(dx) + abs(dy)) + 4
    a = Image.new('L', (im.size[0] + 2 * pad, im.size[1] + 2 * pad), 0)
    a.paste(im.getchannel('A'), (pad, pad))
    a = a.filter(ImageFilter.GaussianBlur(sig)).point(lambda v: int(v * sh['d'] / 100.0))
    layer = Image.new('RGBA', a.size, (0, 0, 0, 255))
    layer.putalpha(a)
    paste_clip(dst, layer, R(o['x'] - pad + dx), R(o['y'] - pad + dy))


def knob_ticks(o):
    """a knob's ticks alone (the body turns in its filmstrip): the editor's knob picture without the body"""
    sz = o['_sz']
    d = int(round(sz * 0.47 * 2 * 400 / 344)); tl = max(3, int(round(sz * 0.05))); gap = 2
    mg = max(gap + tl + 3, int(d * 0.24) + 2); D = d + 2 * mg
    A = 4; T = Image.new('L', (D * 2 * A, D * 2 * A), 0); td = ImageDraw.Draw(T); ca = D * 2 * A / 2
    r0 = (d / 2 + gap) * 2 * A; r1 = r0 + tl * 2 * A; wd = max(2, int(round(max(1.3, sz * 0.014) * 2 * A)))
    for i in range(11):
        t_ = np.radians(-135 + 27 * i)
        td.line((ca + np.sin(t_) * r0, ca - np.cos(t_) * r0, ca + np.sin(t_) * r1, ca - np.cos(t_) * r1), fill=255, width=wd)
    im = Image.new('RGBA', (D * 2, D * 2), (0, 0, 0, 0))
    im.paste((22, 22, 22), (0, 0), T.resize((D * 2, D * 2), Image.LANCZOS))
    return im, d, D


_frames = None


def knob_frames():
    """the knob body rendered at every one of the 128 angles (the user's knob render, white skirt, black cap), cached"""
    global _frames
    if _frames is None:
        cache = os.path.join(ROOT, 'build', 'cache', 'knob_frames.npy')
        if os.path.exists(cache):
            _frames = np.load(cache)
        else:
            fr = []
            for k in range(KNOB_FRAMES):
                ang = -SPAN + 2 * SPAN * k / (KNOB_FRAMES - 1)
                fr.append(np.asarray(knob_inv.render((.06, .06, .065), ang).resize((252, 252), Image.LANCZOS)))
            _frames = np.stack(fr)
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            np.save(cache, _frames)
    return _frames


# ------------------------------------------------------------------------------------------------ TUI.json pieces (as LXRXXL ZYNTH's)
def bounds_s(x, y, w, h):
    return "%d %d %d %d" % (R(x), R(y), R(w), R(h))


def sub(name, typ, data, b, visible="Always"):
    return {"version": 2, "componentData": {"version": 1, "name": name, "type": typ, "data": data},
            "handle remapping": {"version": 1, "map": []},
            "bounds": {"version": 2, "acceptsHWFocus": "No", "showWhenDataModelInvalid": "Show", "whenVisible": visible,
                       "boundsType": "Absolute", "bounds": b, "additionalInvalidatingHandles": []}}


def focus(w, h):
    return sub("Focus", "Focus", {"version": 1, "backgroundColour": "00000000", "outlineColour": "00000000",
                                  "backgroundInset": 2.0, "outlineThickness": 0.0}, bounds_s(0, 0, w, h), "WhenFocussed")


def action(on, handler, extra=""):
    return {"version": 2, "onAction": on, "handler": handler, "handleName": "" if handler == "Show Overlay" else "Data",
            "additionalData": extra, "handle remapping": {"version": 1, "map": []}}


KNOB_ACTIONS = [action("Mouse Down", "Q-Link"), action("Double Click", "Show Overlay", "knob overlay"),
                action("Enter Pressed", "Show Overlay", "knob overlay")]
KEY_ACTIONS = [action("Mouse Down", "Q-Link"), action("Enter Pressed", "Toggle Switch")]
RADIO_ACTIONS = [action("Mouse Down", "Q-Link")]


def definition(key, actions, parts, ignore=False):
    return {"key": key, "value": {
        "version": 4, "actions": actions,
        "backgroundData": {"version": 1, "focussed": {"version": 1, "colour": "0", "image": ""},
                           "unfocussed": {"version": 1, "colour": "0", "image": ""}},
        "ignoreMousePresses": ignore, "disableCoarseDataWheel": False, "repeats": 1, "hideQLinkBounds": True,
        "componentsData": parts}}


def filmstrip(name, img, frames, w, h, drag="Vertical", x=0, y=0):
    return sub(name, "Knob", {"version": 5, "knobType": "FilmStrip", "filmStrip": img, "numFrames": frames,
                              "invert": False, "dragOrientation": drag, "handleName": "Data"}, bounds_s(x, y, w, h))


def button(on_img, off_img, bid, n, w, h):
    return sub("Button", "Button", {"version": 2, "onImage": on_img, "offImage": off_img, "buttonId": bid,
                                    "numButtonsInGroup": n, "handleName": "Data", "gestureBehaviour": "Instant"},
               bounds_s(0, 0, w, h))


def value_label(w, h, px, colour="d4292c"):
    """MPC's own text: the parameter's value (Titillium Web, the font MPC renders)"""
    return sub("Value", "Label", {"version": 1, "textStyle": {"version": 1, "font": {"version": 1, "name": "Titillium Web",
                                                                                  "style": "SemiBold", "height": px},
                                                            "colour": "ff" + colour,
                                                            "justification": "horizontallyCentred verticallyCentred",
                                                            "case": "Original"},
                                  "type": "Value", "handleName": "Data"}, bounds_s(0, 0, w, h))


def placed(dkey, name, index, rect, focus_on=True):
    x, y, w, h = rect
    return {"version": 2,
            "componentData": {"version": 1, "name": name, "type": dkey, "data": {"version": 1, "handleName": "Data"}},
            "handle remapping": {"version": 1, "map": [{"key": "Data", "value": "Parameter %d" % index}]},
            "bounds": {"version": 2, "acceptsHWFocus": "Yes" if focus_on else "No", "showWhenDataModelInvalid": "Hide",
                       "whenVisible": "Always", "boundsType": "Absolute", "bounds": bounds_s(x, y, w, h),
                       "additionalInvalidatingHandles": []}}


def picture(img, rect, index, option, count):
    """an image shown while parameter index is at option (of count): MPC's IndexedEnabling"""
    c = sub("Picture", "Image", {"version": 2, "imageType": "Regular", "colour": "0", "image": img}, bounds_s(*rect))
    c["bounds"]["additionalInvalidatingHandles"] = ["IndexedEnabling/%d/%d/Parameter %d" % (option, count, index)]
    return c


class Skin:
    def __init__(self, skin, params):
        self.skin = skin
        self.index = {p["key"]: i for i, p in enumerate(params)}
        self.params = params
        self.nopts = {p["key"]: len(p.get("options") or []) for p in params}
        self.defs = []
        self.used = set()
        self.saved = {}

    def save(self, img, name, rgb=True):
        """write a picture once (identical pictures share one file)"""
        data = img.convert("RGB" if rgb else "RGBA")
        h = hash(data.tobytes()) ^ hash(data.size) ^ hash(rgb)
        if h in self.saved:
            return self.saved[h]
        base, n = name[:-4], 2
        while name in self.used:
            name = "%s_%d.png" % (base, n)
            n += 1
        data.save(os.path.join(self.skin, name))
        self.used.add(name)
        self.saved[h] = name
        return name

    def has_def(self, key):
        return any(d["key"] == key for d in self.defs)


def clip(o):
    """the object's rectangle on the page, and where the page starts inside its picture"""
    x0, y0 = max(0, o['x']), max(0, o['y'])
    x1, y1 = min(W, o['x'] + o['w']), min(H, o['y'] + o['h'])
    return (x0, y0, x1 - x0, y1 - y0), (x0 - o['x'], y0 - o['y'])


def over(bg, o, im):
    """the page under the object with the picture on it (the object's rectangle, clipped to the page)"""
    rect, (ox, oy) = clip(o)
    out = bg.crop((rect[0], rect[1], rect[0] + rect[2], rect[1] + rect[3])).convert('RGBA')
    out.alpha_composite(scaled(im, o), (0, 0), (ox, oy, ox + rect[2], oy + rect[3]))
    return out, rect


# ------------------------------------------------------------------------------------------------ fader geometry
# the cap's centre (top = maximum, bottom = minimum) inside each fader picture, native px: LXRXXL ZYNTH's travels
def fader_cap(o):
    fid = o['id']
    thumb = Image.open(os.path.join(ROOT, 'art', 'src', 'thumb_v.png')).convert('RGBA')
    if fid.startswith('fader_'):
        cap = thumb.resize((12, 22), Image.LANCZOS)
        return (cap, 22.0, 191.0) if '_M' in fid else (cap, 25.0, 194.0)
    if fid == 'master':
        return thumb.resize((20, 36), Image.LANCZOS), 18.4, 485.0
    return thumb.resize((16, 28), Image.LANCZOS), 13.6, 403.5


# ------------------------------------------------------------------------------------------------ the pages
def build_page(sk, pg, tab, final, MACH, TAGS, vis):
    objs = {o['id']: o for o in pg.objs}
    t = "fvm"[tab]
    kids = []
    seen_focus = set()
    bg = Image.fromarray(np.clip(S.BG, 0, 255).astype('uint8')).convert('RGBA')

    # ---- which objects change (their picture on the background is the empty or resting one)
    V = [PG.voice(0), PG.voice(1)]
    knobs = PG.FRONT_KNOBS if tab == 0 else PG.mixer_knobs() if tab == 2 else {}
    keys = PG.FRONT_KEYS if tab == 0 else {**V[0]['keys'], **V[1]['keys']} if tab == 1 else PG.MIXER_KEYS
    faders = {**V[0]['faders'], **V[1]['faders']} if tab == 1 else PG.MIXER_FADERS if tab == 2 else {}
    names = PG.FRONT_NAMES if tab == 0 else {**V[0]['names'], **V[1]['names']} if tab == 1 else \
        {"name%d" % n: ("mx_mach%d" % n, None) for n in range(1, 9)}
    empty = set(names)
    if tab == 0:
        empty |= {'fx_window'}
    if tab == 1:
        empty |= {v[k][0] for v in V for k in ('track', 'machine', 'sound')} | {'screen_status'}
    if tab == 2:
        empty |= {"num%d" % n for n in range(1, 9)}

    def param_of(oid):
        for d in (knobs, keys, faders):
            if oid in d:
                return d[oid]
        if oid in names:
            return names[oid][0]
        if oid.startswith('bank_'):
            return 'mix_bank'
        return {'fx_window': 'fx_sel', 'display': 'disp1 disp2 disp3', 'screen_status': 'readout'}.get(oid) or \
            next((v[k][1] for v in V for k in ('track', 'machine', 'sound') if v[k][0] == oid), None)

    # ---- the background, object by object in the editor's order
    for o in pg.objs:
        oid, typ = o['id'], o['type']
        if oid == 'display':
            im = display_window(o)
        elif typ == 'knob':
            ticks, d, D = knob_ticks(o)
            shade(bg, scaled(o['_im'], o), o)
            im = ticks
        elif typ == 'key':
            im = redraw(o, False)
            shade(bg, scaled(im, o), o)
        elif oid in empty:
            im = box_pic(o, '')
        else:
            im = o['_im']
        paste_clip(bg, scaled(im, o), o['x'], o['y'])
        final.append(dict(page=pg.name, id=oid, type=typ, x=o['x'], y=o['y'], w=o['w'], h=o['h'], parameter=param_of(oid)))

    def place(dkey, name, key, rect, focus_on=None):
        f = key not in seen_focus if focus_on is None else focus_on
        seen_focus.add(key)
        kids.append(placed(dkey, name, sk.index[key], rect, f))

    # ---- knobs
    fr = knob_frames()
    for oid, key in knobs.items():
        o = objs[oid]
        _, d, D = knob_ticks(o)
        s = max(8, R(d * o['w'] / float(D)))               # the body's size on the page
        cx, cy = o['x'] + o['w'] / 2.0, o['y'] + o['h'] / 2.0
        if s <= KNOB_MAX:
            n, num = KNOB_FRAMES, KNOB_FRAMES - 1
        else:
            n = min(101, 16384 // s); num = n
        name = "mk_knob_%d_%d.png" % (s, n)
        if name not in sk.used:
            strip = Image.new("RGBA", (s, s * n), (0, 0, 0, 0))
            for k in range(n):
                src = fr[R(k * (KNOB_FRAMES - 1) / float(n - 1))]
                strip.paste(Image.fromarray(src, 'RGBA').resize((s, s), Image.LANCZOS), (0, k * s))
            assert strip.size[1] <= 16384
            strip.save(os.path.join(sk.skin, name))
            sk.used.add(name)
        tb = s if tab == 2 else max(s, 60)                 # a finger-sized touch box around small knobs (the mixer's sit closer: their own size)
        dkey = "mkKnob_%d_%d" % (s, tb)
        if not sk.has_def(dkey):
            sk.defs.append(definition(dkey, KNOB_ACTIONS, [focus(tb, tb), filmstrip("Knob", name, num, s, s, "Vertical", (tb - s) // 2, (tb - s) // 2)]))
        place(dkey, key, key, (R(cx - tb / 2.0), R(cy - tb / 2.0), tb, tb))

    # ---- faders: the cap along the slot
    for oid, key in faders.items():
        o = objs[oid]
        cap, top, bot = fader_cap(o)
        sw, sh = o['_im'].size
        frames = min(101, MAX_STRIP // o['h'])
        strip = Image.new("RGB", (o['w'], o['h'] * frames))
        under = bg.crop((o['x'], o['y'], o['x'] + o['w'], o['y'] + o['h'])).convert('RGBA')
        for k in range(frames):
            v = k / float(frames - 1)
            f = Image.new('RGBA', (sw, sh), (0, 0, 0, 0))
            f.alpha_composite(cap, ((sw - cap.size[0]) // 2, R(bot + (top - bot) * v - cap.size[1] / 2.0)))
            frame = under.copy()
            frame.alpha_composite(scaled(f, o))
            strip.paste(frame.convert('RGB'), (0, k * o['h']))
        name = sk.save(strip, "mk_%s_fader_%s.png" % (t, oid))
        tb = max(56, o['w'])
        dkey = "mkFader_%s_%s" % (t, oid)
        sk.defs.append(definition(dkey, KNOB_ACTIONS, [focus(tb, o['h']), filmstrip("Fader", name, frames, o['w'], o['h'], "Vertical", (tb - o['w']) // 2, 0)]))
        place(dkey, key, key, (o['x'] - (tb - o['w']) // 2, o['y'], tb, o['h']))

    # ---- keys: unlit and lit
    def key_control(oid, key, bid=1, group=1):
        o = objs[oid]
        off, rect = over(bg, o, redraw(o, False))
        on, _ = over(bg, o, redraw(o, True))
        # the key itself (its picture is wider: room the shade once took), so neighbouring keys' touch areas stay apart
        a = scaled(redraw(o, False), o).getchannel('A').point(lambda v: 255 if v > 200 else 0)
        _, (ox, oy) = clip(o)
        bb = a.crop((ox, oy, ox + rect[2], oy + rect[3])).getbbox()
        if bb:
            off, on = off.crop(bb), on.crop(bb)
            rect = (rect[0] + bb[0], rect[1] + bb[1], bb[2] - bb[0], bb[3] - bb[1])
        on_n = sk.save(on, "mk_%s_key_%s_on.png" % (t, oid))
        off_n = sk.save(off, "mk_%s_key_%s_off.png" % (t, oid))
        dkey = "mkKey_%s_%s" % (t, oid)
        if group == 1:
            sk.defs.append(definition(dkey, KEY_ACTIONS, [focus(rect[2], rect[3]), button(on_n, off_n, 1, 1, rect[2], rect[3])]))
            place(dkey, key, key, rect)
        else:
            sk.defs.append(definition(dkey, RADIO_ACTIONS, [button(on_n, off_n, bid, group, rect[2], rect[3])]))
            place(dkey, "%s %d" % (key, bid), key, rect)

    for oid, key in keys.items():
        key_control(oid, key)
    if tab == 2:   # the bank keys: a radio pair on the bank parameter
        key_control('bank_1_8', 'mix_bank', 0, 2)
        key_control('bank_9_16', 'mix_bank', 1, 2)

    # ---- name boxes that follow a machine: one picture per machine
    for oid, (pkey, k) in names.items():
        o = objs[oid]
        count = sk.nopts[pkey]                             # a track's machine: the 13 synths; the FX window's: all 20
        for m in range(count):
            text = TAGS[m] if k is None else (vis[m][k] if k < len(vis[m]) else '')
            pic, rect = over(bg, o, box_pic(o, text))
            name = sk.save(pic, "mk_%s_name_%s_%d.png" % (t, oid, m))
            kids.append(picture(name, rect, sk.index[pkey], m, count))

    def selector(oid, key, texts, fs=None, font=None):
        """a screen whose text is the parameter's option: a filmstrip (turn, drag, the data wheel, a Q-Link)"""
        o = objs[oid]
        rect, _ = clip(o)
        strip = Image.new("RGB", (rect[2], rect[3] * len(texts)))
        for i, txt in enumerate(texts):
            pic, _ = over(bg, o, box_pic(o, txt, fs, font))
            strip.paste(pic.convert('RGB'), (0, i * rect[3]))
        name = sk.save(strip, "mk_%s_sel_%s.png" % (t, oid))
        dkey = "mkSel_%s_%s" % (t, oid)
        sk.defs.append(definition(dkey, KNOB_ACTIONS, [focus(rect[2], rect[3]), filmstrip("Selector", name, len(texts), rect[2], rect[3])]))
        place(dkey, key, key, rect)

    def live_text(oid, key, px):
        o = objs[oid]
        rect = (o['x'] + 6, o['y'] + 3, o['w'] - 12, o['h'] - 6)
        dkey = "mkText_%s_%s" % (t, oid)
        sk.defs.append(definition(dkey, [], [value_label(rect[2], rect[3], px)], ignore=True))
        kids.append(placed(dkey, key, sk.index[key], rect, False))

    if tab == 0:
        # ---- the display: three characters and their dots
        o = objs['display']
        cells = display_cells(o)
        base = display_window(o)
        for ci, cell in enumerate(cells):
            for gi, ch in enumerate(gen_params.GLYPHS):
                im = base.copy()
                draw_glyph(im, cell, ch)
                pic, rect = over(bg, o, im)
                x, y, w, h = cell
                fx0, fx1 = R(x * o['w'] / float(base.size[0])), R((x + w) * o['w'] / float(base.size[0]))   # the cell on the page
                piece = pic.crop((fx0, 0, fx1, pic.size[1]))
                name = sk.save(piece, "mk_f_glyph_%d_%d.png" % (ci, gi))
                kids.append(picture(name, (rect[0] + fx0, rect[1], fx1 - fx0, rect[3]), sk.index["disp%d" % (ci + 1)], gi, len(gen_params.GLYPHS)))
        for ci, cell in enumerate(cells):
            x, y, w, h = cell
            r = max(2, R(h * 0.055))
            dx, dy = x + w - r - 1, y + h - r - 1
            im = base.copy()
            draw_glyph(im, cell, ' ')
            ImageDraw.Draw(im).ellipse((dx - r, dy - r, dx + r, dy + r), fill=(0xf0, 0x30, 0x32, 255))
            pic, rect = over(bg, o, im)
            kx, ky = o['w'] / float(base.size[0]), o['h'] / float(base.size[1])
            box_ = (int((dx - r - 1) * kx), int((dy - r - 1) * ky), int(math.ceil((dx + r + 2) * kx)), int(math.ceil((dy + r + 2) * ky)))
            name = sk.save(pic.crop(box_), "mk_f_dot_%d.png" % ci)
            kids.append(picture(name, (rect[0] + box_[0], rect[1] + box_[1], box_[2] - box_[0], box_[3] - box_[1]), sk.index["dot%d" % (ci + 1)], 1, 2))
        # ---- the FX window: "FX 1" .. "FX 7" and the effect's name, and over them the selector that steps the effect
        o = objs['fx_window']
        rect, _ = clip(o)
        cut = R(rect[2] * 0.40)
        for i in range(16):
            pic, _ = over(bg, o, box_pic(o, "FX %d" % (i + 1), align='r', part=(0, 0.40)))
            name = sk.save(pic.crop((0, 0, cut, rect[3])), "mk_f_fxtrk_%d.png" % i)
            kids.append(picture(name, (rect[0], rect[1], cut, rect[3]), sk.index["fx_trk"], i, 16))
        for m in range(len(MACH)):
            pic, _ = over(bg, o, box_pic(o, MACH[m], align='l', part=(0.40, 1)))
            name = sk.save(pic.crop((cut, 0, rect[2], rect[3])), "mk_f_fxmach_%d.png" % m)
            kids.append(picture(name, (rect[0] + cut, rect[1], rect[2] - cut, rect[3]), sk.index["fx_mach"], m, len(MACH)))
        clear = Image.new("RGBA", (rect[2], rect[3] * NFX), (0, 0, 0, 0))
        clear.save(os.path.join(sk.skin, "mk_f_sel_fx.png"))
        sk.used.add("mk_f_sel_fx.png")
        sk.defs.append(definition("mkSel_f_fx", KNOB_ACTIONS, [focus(rect[2], rect[3]), filmstrip("Selector", "mk_f_sel_fx.png", NFX, rect[2], rect[3])]))
        place("mkSel_f_fx", "fx_sel", "fx_sel", rect)
    if tab == 1:
        for v in V:
            selector(v['track'][0], v['track'][1], ["TRACK %d" % (i + 1) for i in range(16)])
            selector(v['machine'][0], v['machine'][1], MACH[:sk.nopts[v['machine'][1]]])
            live_text(v['sound'][0], v['sound'][1], max(14, objs[v['sound'][0]]['h'] - 12))
        live_text('screen_status', 'readout', max(14, objs['screen_status']['h'] - 8))
    if tab == 2:
        for n in range(1, 9):
            o = objs['num%d' % n]
            for b in range(2):
                pic, rect = over(bg, o, box_pic(o, str(n + 8 * b)))
                name = sk.save(pic, "mk_m_num_%d_%d.png" % (n, b))
                kids.append(picture(name, rect, sk.index["mix_bank"], b, 2))
    return bg, kids


# ------------------------------------------------------------------------------------------------ the display
def display_window(o):
    sw, sh = o['_im'].size
    big = Image.new('RGBA', (sw * SS, sh * SS), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, sw * SS - 1, sh * SS - 1), 6 * SS, fill=(8, 5, 5, 255), outline=BOX_LINE, width=2 * SS)
    return big.resize((sw, sh), Image.LANCZOS)


def display_cells(o):
    """the three characters' cells inside the display's picture (native px)"""
    sw, sh = o['_im'].size
    cw = (sw - 16) / 3.0
    return [(R(8 + i * cw), 6, R(cw), sh - 12) for i in range(3)]


def draw_glyph(im, cell, ch):
    x, y, w, h = cell
    fs = int(min(h * 0.86, w * 1.25))
    big = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    f = S.F(fs * SS, 'DSEG14Classic-Italic.ttf')
    l_, t_, r_, b_ = d.textbbox((0, 0), '~', font=f)
    px, py = (w * SS - (r_ - l_)) / 2 - l_, (h * SS - (b_ - t_)) / 2 - t_
    d.text((px, py), '~', font=f, fill=(42, 9, 10, 255))
    if ch != ' ':
        d.text((px, py), ch, font=f, fill=(0xf0, 0x30, 0x32, 255))
    im.alpha_composite(big.resize((w, h), Image.LANCZOS), (x, y))


# ------------------------------------------------------------------------------------------------ main
def machine_tables():
    """the machines' names, tags and the knobs each one shows (the mixer's sends replace TRK and L1..L4)"""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    defs = json.load(open(os.path.join(ROOT, 'src', 'machines', 'machines.json')))
    vis = []
    for m in defs:
        vis.append([p for p in m['params'] if not (m['efx'] and (p == 'TRK' or p in ('L1', 'L2', 'L3', 'L4')))])
    return gen_params.MACHINES, gen_params.TAGS, vis


def overlay(pg, bg, path):
    im = bg.convert('RGB').copy()
    d = ImageDraw.Draw(im)
    f = S.F(9)
    col = {'knob': (0, 110, 255), 'key': (0, 150, 60), 'fader': (190, 0, 190), 'namebox': (255, 120, 0), 'screen': (220, 0, 0), 'text': (90, 90, 90)}
    for o in pg.objs:
        c = col[o['type']]
        d.rectangle((o['x'], o['y'], o['x'] + o['w'] - 1, o['y'] + o['h'] - 1), outline=c)
        d.text((o['x'] + 2, o['y'] + 1), o['id'], font=f, fill=c)
    im.save(path)


def main(skin):
    tui_path = os.path.join(skin, "TUI.json")
    tui = json.load(open(tui_path))
    cdefs = tui["pageData"]["componentDefinitions"]
    defs = cdefs["localComponentDefinitions"]
    params = json.load(open(os.path.join(ROOT, "params.json")))["params"]
    sk = Skin(skin, params)
    MACH, TAGS, vis = machine_tables()
    pages, final = {}, []
    os.makedirs(os.path.join(ROOT, 'layout'), exist_ok=True)
    for tab, name in enumerate(PG.TABS):
        pg = [p for p in S.PAGES if p.name == name][0]
        bg, kids = build_page(sk, pg, tab, final, MACH, TAGS, vis)
        bgname = "mk_bg_%d.png" % tab
        bg.convert("RGB").save(os.path.join(skin, bgname))
        sk.used.add(bgname)
        overlay(pg, bg, os.path.join(ROOT, 'layout', 'overlay_%s.png' % name.lower()))
        pages[name] = [sub("Background", "Image", {"version": 2, "imageType": "Regular", "colour": "0", "image": bgname},
                           bounds_s(0, 0, W, H))] + kids
    # every Q-Link key has a control on its page
    for tab, name in enumerate(PG.TABS):
        for keys in PG.qlink_pages(tab):
            for key in keys:
                idx = "Parameter %d" % sk.index[key]
                if not any((c.get("handle remapping", {}).get("map") or [{}])[0].get("value") == idx and c["componentData"]["type"] != "Image" for c in pages[name]):
                    raise SystemExit("skin: %s (Q-Link, %s) has no control on the page" % (key, name))
    keep = []
    for e in defs:
        tabname = e["key"].split("|")[0]
        if "|" in e["key"] and tabname in pages:
            e["value"]["componentsData"] = pages[tabname]
            e["value"]["backgroundData"] = {"version": 1, "focussed": {"version": 1, "colour": "ffcdcbc6", "image": ""},
                                            "unfocussed": {"version": 1, "colour": "ffcdcbc6", "image": ""}}
            keep.append(e)
    cdefs["localComponentDefinitions"] = keep + sk.defs
    json.dump(tui, open(tui_path, "w"), indent=1)
    for f in os.listdir(skin):
        if f.endswith(".png") and f not in sk.used:
            os.remove(os.path.join(skin, f))
    json.dump({"plugin": "MAKINA", "canvas": [W, H], "shade": S.SHADE, "objects": final},
              open(os.path.join(ROOT, 'layout', 'MAKINA_layout_final.json'), 'w'), indent=1)
    print("skin: %d definitions, %d pictures" % (len(sk.defs), len(sk.used)))


if __name__ == "__main__":
    main(sys.argv[1])

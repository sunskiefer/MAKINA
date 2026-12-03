#!/usr/bin/env python3
"""Draw a page of the built skin as MPC would, from TUI.json and its pictures, with chosen parameter values.
    python3 tools/preview.py "<skin>/Plugin Skins" FRONT out.png [key=value ...]   (values 0..1; options: their index)
Knobs and faders show the frame of their value, keys their lit or unlit picture, pictures the one their option picks;
MPC's own texts (the sound's name, the status line) are drawn in Titillium-like plain text if given as key=text."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

def main(skin, tab, out, vals):
    tui = json.load(open(os.path.join(skin, "TUI.json")))
    defs = {d["key"]: d["value"] for d in tui["pageData"]["componentDefinitions"]["localComponentDefinitions"]}
    params = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "params.json")))["params"]
    idx = {p["key"]: i for i, p in enumerate(params)}
    val = {}
    for i, p in enumerate(params):
        v = vals.get(p["key"], p.get("default", 0))
        val[i] = v
    page = [v for k, v in defs.items() if k.split("|")[0] == tab][0]
    im = Image.new("RGBA", (1280, 628), (0, 0, 0, 255))
    def R(b): return [int(x) for x in b.split()]
    def draw(c, ox, oy, pidx):
        cd = c["componentData"]; b = R(c["bounds"]["bounds"]); x, y, w, h = ox + b[0], oy + b[1], b[2], b[3]
        for hnd in c["bounds"].get("additionalInvalidatingHandles", []):
            _, i, n, p = hnd.split("/"); p = int(p.split()[-1])
            if int(round(float(val[p]))) != int(i): return
        m = c.get("handle remapping", {}).get("map") or []
        if m: pidx = int(m[0]["value"].split()[-1])
        t = cd["type"]; d = cd["data"]
        if t == "Image":
            if d.get("image"): im.alpha_composite(Image.open(os.path.join(skin, d["image"])).convert("RGBA").resize((w, h)), (x, y))
        elif t == "Knob":
            s = Image.open(os.path.join(skin, d["filmStrip"])).convert("RGBA"); n = s.size[1] // h
            p = params[pidx]; v = float(val[pidx]); no = len(p.get("options") or [])
            f = int(round(v)) if no else int(round(v * (n - 1)))
            im.alpha_composite(s.crop((0, f * h, w, f * h + h)), (x, y))
        elif t == "Button":
            on = float(val[pidx]) >= 0.5 if d["numButtonsInGroup"] == 1 else int(round(float(val[pidx]))) == d["buttonId"]
            im.alpha_composite(Image.open(os.path.join(skin, d["onImage"] if on else d["offImage"])).convert("RGBA"), (x, y))
        elif t == "Label":
            txt = vals.get(params[pidx]["key"] + ".text", "")
            if txt:
                f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(d["textStyle"]["font"]["height"] * 0.66))
                ImageDraw.Draw(im).text((x + w / 2, y + h / 2), txt, font=f, fill=(0xd4, 0x29, 0x2c, 255), anchor="mm")
        elif t in defs:
            for k in defs[t]["componentsData"]: draw(k, x, y, pidx)
    for c in page["componentsData"]: draw(c, 0, 0, None)
    im.convert("RGB").save(out)

if __name__ == "__main__":
    kv = {}
    for a in sys.argv[4:]:
        k, v = a.split("=", 1)
        try: kv[k] = float(v)
        except ValueError: kv[k + ".text"] = v
    main(sys.argv[1], sys.argv[2], sys.argv[3], kv)

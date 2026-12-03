#!/usr/bin/env python3
"""The single source of MAKINA's plugin parameters: writes params.json (mpc-vst-plugins), src/param_ids.h,
src/param_map.h and src/ids.h. MPC stores a project's values by parameter index: parameters are only ever appended.

Kinds (param_map.h):
  SND    knob k of the selected track's machine (FRONT: the eight sound knobs)
  FX     knob k of the effect the FX window shows (FRONT: the seven effect knobs)
  VP     VOICE page: side A/B, row 1 the machine's eight parameters, row 2 the track's eight track-effect parameters
  MIX    MIXER: the strip n of the bank shown (level, pan, the seven sends), the master
  UI     selectors and the two step knobs
  BUTTON a key: a text parameter whose "<key>_on" is its LED; any value the host sends is a press
  SHOW   read-only: the display's characters and dots, the machine pictures, MPC-text readouts"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLYPHS = " 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-+/"
# the machine selector's order (tools/gen_machines.py): the 13 synths, then the 7 effects
MACHINES = ["SISMO", "ATLANTIS", "BLEEPS", "ERRANT", "DUB STAB", "SWARM", "REESE", "RISER", "NOISE", "PULSO", "PIZZA",
            "BREATH", "WAVETABLE", "ECHO", "REVERB", "SIDECHAIN", "FILTER", "CRUSHER", "CRUSH LT", "RESSON"]
SYNTHS = MACHINES[:13]                                    # what a track can hold; the seven effects are always there
TAGS = ["SI", "AT", "BL", "ER", "ST", "SW", "RS", "NS", "NL", "PU", "PZ", "BR", "WT", "EC", "RV", "SC", "FG", "CR", "CL", "RN"]
SENDS = ["EC", "RV", "SC", "FG", "CR", "CL", "RN"]            # the mixer's send knobs: one per effect machine
SEND_NAMES = ["ECHO", "REVERB", "SIDECHAIN", "FILTER", "CRUSHER", "CRUSH LT", "RESSON"]
TFX = ["AMD", "AMF", "EQF", "EQG", "FLTF", "FLTW", "FLTQ", "SRR"]   # the track effects (VOICE page, second row)
TFX_DEF = [0.0, 0.5, 0.5, 0.5, 0.0, 1.0, 0.0, 0.0]
AMOUNTS = ["%d%%" % (i * 10) for i in range(11)]
TRACKS = [str(i + 1) for i in range(16)]

STEP_FN = ["VEL", "", "", "", "LAST", "MODE", "TRNS", "SCAL", "ARP", "", "RND", "CLR", "COPY", "PSTE", "BANK", "PATT"]
BUTTONS = [("trk%d" % (i + 1), "TRACK %d" % (i + 1)) for i in range(16)] + \
          [("link", "LINK"), ("mute", "MUTE"), ("shift", "SHIFT"), ("play", "PLAY"), ("stop", "STOP"), ("rec", "REC"),
           ("barl", "BAR <"), ("barr", "BAR >"), ("octd", "-1 OCT"), ("octu", "+1 OCT"), ("tap", "TAP")] + \
          [("st%d" % (i + 1), "STEP %d" % (i + 1) + (" / " + n if n else "")) for i, n in enumerate(STEP_FN)] + \
          [("srnd", "STEP RANDOM"), ("rnd", "SOUND RANDOM"), ("panic", "PANIC")] + \
          [("v%s_%s" % (s, k), "VOICE %s %s" % (s.upper(), n)) for s in "ab"
           for k, n in (("mprev", "MACHINE <"), ("mnext", "MACHINE >"), ("sprev", "SOUND <"), ("snext", "SOUND >"))] + \
          [("mute%d" % (i + 1), "MUTE %d" % (i + 1)) for i in range(8)] + \
          [("solo%d" % (i + 1), "SOLO %d" % (i + 1)) for i in range(8)]
UI = ["SEL", "VEL", "LVL", "RND_AMT", "SRND_AMT", "FXSEL", "MACH", "VA_TRK", "VB_TRK", "VA_MACH", "VB_MACH", "BANK", "KIT"]
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_factory as _gf  # the kits' names (MPC's PRESET menu)
KITS = [k[0] for k in _gf.KITS]
SHOW = ["DISP1", "DISP2", "DISP3", "DOT1", "DOT2", "DOT3", "FXMACH", "READOUT", "VA_SND", "VB_SND"] + ["MXMACH%d" % (i + 1) for i in range(8)] + ["FXTRK"]


def glyph_names():
    return ["_" if c == " " else c for c in GLYPHS]


def cont(key, name, d, kind, pid):
    e = {"key": key, "name": name, "min": 0, "max": 1, "default": d, "kind": kind, "id": pid}
    # the knobs that change with the track, the machine or the mixer's bank tell MPC their name now ("T3 CUT") and,
    # for a machine's knob, the value as the machine names it ("LP", "1/16")
    if kind in ("SND", "FX", "VP", "MIX") and key != "mix_master" or key in ("lvl", "sel"):
        e["dynamic_name"] = True
    if kind in ("SND", "FX", "VP"):
        e["dynamic_display"] = True
    return e


def opt(key, name, options, d, kind, pid, **kw):
    e = {"key": key, "name": name, "options": options, "default": d, "kind": kind, "id": pid}
    e.update(kw)
    return e


def text(key, name, kind, pid):
    return {"key": key, "name": name, "display": "string", "min": 0, "max": 1, "default": 0, "kind": kind, "id": pid}


def params():
    out = []
    for k in range(8):
        out.append(cont("p%d" % (k + 1), "SOUND %d" % (k + 1), 0.5, "SND", str(k)))
    for k in range(7):
        out.append(cont("e%d" % (k + 1), "EFFECT %d" % (k + 1), 0.5, "FX", str(k)))
    out.append(cont("lvl", "TRACK LEVEL", 0.8, "UI", "UI_LVL"))
    out.append(cont("sel", "SELECT / GATE", 0, "UI", "UI_SEL"))
    out.append(cont("vel", "VELOCITY", 0.79, "UI", "UI_VEL"))
    out.append(opt("srnd_amt", "STEP RND AMT", AMOUNTS, 5, "UI", "UI_SRND_AMT"))
    out.append(opt("rnd_amt", "SOUND RND AMT", AMOUNTS, 5, "UI", "UI_RND_AMT"))
    out.append(opt("fx_sel", "FX", SEND_NAMES, 0, "UI", "UI_FXSEL", refresh_display=True))
    out.append(opt("machine", "MACHINE", SYNTHS, 0, "UI", "UI_MACH", refresh_display=True))
    for i in range(3):
        out.append(opt("disp%d" % (i + 1), "DISPLAY %d" % (i + 1), glyph_names(), 0, "SHOW", "SH_DISP%d" % (i + 1)))
    for i in range(3):
        out.append(opt("dot%d" % (i + 1), "DOT %d" % (i + 1), ["off", "on"], 0, "SHOW", "SH_DOT%d" % (i + 1)))
    out.append(opt("fx_mach", "FX MACHINE", MACHINES, 13, "SHOW", "SH_FXMACH"))
    out.append(opt("fx_trk", "FX NUMBER", TRACKS, 0, "SHOW", "SH_FXTRK"))
    for k, n in BUTTONS[:46]:
        out.append(text(k, n, "BUTTON", "B_" + k.upper()))
    # ---- VOICE: two tracks side by side
    for s in "ab":
        S = s.upper()
        out.append(opt("v%s_trk" % s, "VOICE %s TRACK" % S, TRACKS, 0 if s == "a" else 1, "UI", "UI_V%s_TRK" % S, refresh_display=True))
        out.append(opt("v%s_mach" % s, "VOICE %s MACHINE" % S, SYNTHS, 0, "UI", "UI_V%s_MACH" % S, refresh_display=True))
        for k in range(8):
            out.append(cont("v%s_p%d" % (s, k + 1), "VOICE %s PARAM %d" % (S, k + 1), 0.5, "VP", str((0 if s == "a" else 16) + k)))
        for k in range(8):
            out.append(cont("v%s_m%d" % (s, k + 1), "VOICE %s %s" % (S, TFX[k]), TFX_DEF[k], "VP", str((0 if s == "a" else 16) + 8 + k)))
        out.append(text("v%s_snd" % s, "VOICE %s SOUND" % S, "SHOW", "SH_V%s_SND" % S))
    for k, n in BUTTONS[46:54]:
        out.append(text(k, n, "BUTTON", "B_" + k.upper()))
    out.append(text("readout", "READOUT", "SHOW", "SH_READOUT"))
    # ---- MIXER: eight strips of the bank shown
    out.append(opt("mix_bank", "MIXER BANK", ["1-8", "9-16"], 0, "UI", "UI_BANK", refresh_display=True))
    for n in range(8):
        out.append(cont("mx_lvl%d" % (n + 1), "LEVEL %d" % (n + 1), 0.8, "MIX", str(n)))
    for n in range(8):
        out.append(cont("mx_pan%d" % (n + 1), "PAN %d" % (n + 1), 0.5, "MIX", str(8 + n)))
    for w, (s, nm) in enumerate(zip(SENDS, SEND_NAMES)):
        for n in range(8):
            out.append(cont("mx_%s%d" % (s.lower(), n + 1), "%s SEND %d" % (nm, n + 1), 0.0, "MIX", str(16 + 8 * w + n)))
    out.append(cont("mix_master", "MASTER", 0.8, "MIX", "72"))
    for n in range(8):
        out.append(opt("mx_mach%d" % (n + 1), "STRIP %d MACHINE" % (n + 1), MACHINES, 0, "SHOW", "SH_MXMACH%d" % (n + 1)))
    for k, n in BUTTONS[54:]:
        out.append(text(k, n, "BUTTON", "B_" + k.upper()))
    # the factory kits: MPC's PRESET menu (vst.json "programs")
    out.append(opt("kit", "KIT", KITS, 0, "UI", "UI_KIT", refresh_display=True))
    return out


def main():
    ps = params()
    keep = ("key", "name", "min", "max", "default", "options", "display", "refresh_display", "dynamic_name", "dynamic_display")
    json.dump({"params": [{k: v for k, v in p.items() if k in keep} for p in ps]}, open(os.path.join(ROOT, "params.json"), "w"), indent=1)
    L = ["/* GENERATED by tools/gen_params.py: do not edit. The plugin's parameters, in VST index order. */", "#pragma once", "enum {"]
    for i, p in enumerate(ps):
        L.append("    P_%s = %d," % (p["key"].upper(), i))
    L += ["    P_COUNT = %d" % len(ps), "};",
          "static const char *const PARAM_KEYS[P_COUNT] __attribute__((unused)) = {" + ", ".join('"%s"' % p["key"] for p in ps) + "};",
          "static const char *const PARAM_NAMES[P_COUNT] __attribute__((unused)) = {" + ", ".join('"%s"' % p["name"] for p in ps) + "};"]
    open(os.path.join(ROOT, "src/param_ids.h"), "w").write("\n".join(L) + "\n")
    M = ["/* GENERATED by tools/gen_params.py: do not edit. What each plugin parameter is inside the engine. */", "#pragma once",
         '#include "ids.h"', '#include "param_ids.h"', "",
         "enum { PK_SND, PK_FX, PK_VP, PK_MIX, PK_UI, PK_BUTTON, PK_SHOW };",
         "typedef struct { unsigned char kind, id, nopts; } ParamMap;",
         "static const ParamMap PARAM_MAP[P_COUNT] __attribute__((unused)) = {"]
    for p in ps:
        M.append("    {PK_%s, %s, %d},   /* %s */" % (p["kind"], p["id"], len(p.get("options") or []), p["key"]))
    M += ["};"]
    open(os.path.join(ROOT, "src/param_map.h"), "w").write("\n".join(M) + "\n")
    E = ["/* GENERATED by tools/gen_params.py: do not edit. */", "#pragma once", "enum {"]
    E += ["    B_%s = %d," % (k.upper(), i) for i, (k, _) in enumerate(BUTTONS)] + ["    NUM_BUTTONS = %d" % len(BUTTONS), "};"]
    E += ["enum { " + ", ".join("UI_" + u for u in UI) + " };", "enum { " + ", ".join("SH_" + s for s in SHOW) + " };",
          '#define GLYPHS "%s"' % GLYPHS, "#define NUM_GLYPHS %d" % len(GLYPHS),
          "static const char *const MACHINE_NAMES[20] __attribute__((unused)) = {" + ", ".join('"%s"' % m for m in MACHINES) + "};",
          "static const char *const TFX_NAMES[8] __attribute__((unused)) = {" + ", ".join('"%s"' % m for m in TFX) + "};",
          "static const float TFX_DEFS[8] __attribute__((unused)) = {" + ", ".join("%sf" % d for d in TFX_DEF) + "};",
          "static const char *const SEND_TAGS[7] __attribute__((unused)) = {" + ", ".join('"%s"' % m for m in SENDS) + "};"]
    open(os.path.join(ROOT, "src/ids.h"), "w").write("\n".join(E) + "\n")
    print("params: %d" % len(ps))


if __name__ == "__main__":
    main()

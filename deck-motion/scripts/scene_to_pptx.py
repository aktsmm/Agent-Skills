#!/usr/bin/env python3
"""scene_to_pptx.py - turn a JSON/YAML scene spec into an editable .pptx with
native PowerPoint animations (p:timing) and Morph transitions (p159:morph).

Usage:
    python scene_to_pptx.py spec.json out.pptx [--report subs.json]

Every shape stays an editable PowerPoint object (text box / auto shape / group
/ picture). Effects that PowerPoint has no native equivalent for (count-up,
blur) are mapped to the nearest native effect and listed in the substitution
report so the user can be told. See references/scene-spec.md for the format.

Colours come from deck.theme (a preset name and/or explicit keys). There is no
built-in default look: a spec without a theme stops with an error.

Speed: deck.motion.slow (e.g. {"motion": {"slow": 1.75}}) multiplies every entrance /
emphasis dur (and the 0.5 s default). Looping effects (repeat set) keep their absolute
dur; delay and Morph dur are not scaled. Absent -> 1.0 (old specs play as before); 1.75
is the recommended value (references/scene-spec.md).

`link` is for hyperlinks only (runs with "link" are underlined); keyword emphasis uses
`emph` (bold, no underline). A theme without dots_alpha gets a bg-aware opacity:
0.18 on a light bg, 0.36 on a dark one.
"""
import argparse
import json
import math
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from deck_theme import resolve_theme

NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
NS_P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
NS_P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"

# Effects that have no native PowerPoint equivalent -> nearest native effect.
SUBSTITUTE = {
    "countup": ("zoom", "数値カウントアップ → ズーム（最終値を表示）"),
    "blur": ("fade", "ブラー遷移 → フェード"),
    "typewriter": ("wipe", "タイプライター → ワイプ（左から）"),
    "glow": ("fade", "グロー → フェード"),
}
FLY_DIR = {"b": 4, "t": 1, "l": 8, "r": 2}
WIPE_DIR = {"l": ("left", 8), "r": ("right", 2), "t": ("up", 1), "b": ("down", 4)}
SHAPES = {"rect": MSO_SHAPE.RECTANGLE, "roundrect": MSO_SHAPE.ROUNDED_RECTANGLE,
          "ellipse": MSO_SHAPE.OVAL, "chevron": MSO_SHAPE.CHEVRON,
          "arrow": MSO_SHAPE.RIGHT_ARROW, "hexagon": MSO_SHAPE.HEXAGON}
ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}


def load_spec(path):
    text = Path(path).read_text(encoding="utf-8")
    if path.endswith((".yaml", ".yml")):
        import yaml
        return yaml.safe_load(text)
    return json.loads(text)


def rgb(hex_):
    return RGBColor.from_string(hex_.lstrip("#").upper())


# --------------------------------------------------------------------------- text
def style_run(run, st, deck):
    f = run.font
    f.size = Pt(st.get("size", 24))
    f.bold = bool(st.get("bold", False))
    f.color.rgb = rgb(st.get("color", deck["theme"]["text"]))
    f.name = st.get("font_latin", deck["fonts"]["latin"])
    rpr = run._r.get_or_add_rPr()
    latin = rpr.find(qn("a:latin"))
    ea = etree.SubElement(rpr, qn("a:ea"))
    ea.set("typeface", st.get("font_ea", deck["fonts"]["ea"]))
    latin.addnext(ea)  # schema order: latin, ea, cs ... hlinkClick
    if st.get("link"):
        run.hyperlink.address = st["link"]
        f.underline = st.get("underline", True)  # blue + underline = links only


def fill_text(tf, s, deck):
    tf.word_wrap = True
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE,
                          "b": MSO_ANCHOR.BOTTOM}[s.get("valign", "t")]
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, Inches(s.get("pad", 0.05)))
    paras = s.get("paragraphs") or [{"text": s.get("text", "")}]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN[para.get("align", s.get("align", "l"))]
        runs = para.get("runs") or [{"text": para.get("text", "")}]
        for r in runs:
            run = p.add_run()
            run.text = r["text"]
            st = {**{k: s[k] for k in ("size", "bold", "color", "font_ea", "font_latin") if k in s},
                  **{k: para[k] for k in ("size", "bold", "color") if k in para}, **r}
            style_run(run, st, deck)


# ------------------------------------------------------------------------- shapes
def add_shape(slide, s, deck):
    t = s.get("type", "text")
    x, y, w, h = (Inches(s[k]) for k in ("x", "y", "w", "h"))
    if t == "text":
        shp = slide.shapes.add_textbox(x, y, w, h)
        fill_text(shp.text_frame, s, deck)
    elif t in SHAPES:
        shp = slide.shapes.add_shape(SHAPES[t], x, y, w, h)
        if s.get("fill"):
            shp.fill.solid()
            shp.fill.fore_color.rgb = rgb(s["fill"])
            if "alpha" in s:
                sf = shp.fill._xPr.find(qn("a:solidFill"))[0]
                a = etree.SubElement(sf, qn("a:alpha"))
                a.set("val", str(int(s["alpha"] * 100000)))
        else:
            shp.fill.background()
        if s.get("line"):
            shp.line.color.rgb = rgb(s["line"])
            shp.line.width = Pt(s.get("line_w", 1.5))
        else:
            shp.line.fill.background()
        if t == "roundrect":
            shp.adjustments[0] = s.get("radius", 0.12)
        if s.get("text") or s.get("paragraphs"):
            fill_text(shp.text_frame, {**s, "valign": s.get("valign", "m")}, deck)
    elif t == "image":
        shp = slide.shapes.add_picture(s["src"], x, y, w, h)
    elif t == "dots":
        shp = add_dot_wave(slide, s, deck)
    else:
        raise ValueError(f"unknown shape type: {t}")
    shp.name = s["name"]
    return shp


def add_dot_wave(slide, s, deck):
    """Background dot wave as ONE group (so it can loop and morph as a unit)."""
    grp = slide.shapes.add_group_shape()
    cols, rows = s.get("cols", 40), s.get("rows", 6)
    x0, y0, w, h = s["x"], s["y"], s["w"], s["h"]
    color = s.get("color", deck["theme"].get("dots", deck["theme"]["accent"]))
    alpha = s.get("alpha", deck["theme"]["dots_alpha"])
    for r in range(rows):
        for c in range(cols):
            fx = c / max(cols - 1, 1)
            amp = h * 0.25
            cy = y0 + h * (r + 0.5) / rows + amp * math.sin(fx * 2 * math.pi * s.get("waves", 1.5) + r * 0.5) / rows
            d = 0.05 + 0.05 * (0.5 + 0.5 * math.sin(fx * math.pi * 3 + r))
            dot = grp.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x0 + fx * w), Inches(cy), Inches(d), Inches(d))
            dot.fill.solid()
            dot.fill.fore_color.rgb = rgb(color)
            sf = dot.fill._xPr.find(qn("a:solidFill"))[0]
            etree.SubElement(sf, qn("a:alpha")).set("val", str(int(alpha * 100000)))
            dot.line.fill.background()
    return grp


# ---------------------------------------------------------------------- animation
class Ids:
    def __init__(self):
        self.n = 2  # 1 = tmRoot, 2 = mainSeq

    def __call__(self):
        self.n += 1
        return str(self.n)


def E(tag, parent=None, **attrs):
    el = etree.Element(qn(tag)) if parent is None else etree.SubElement(parent, qn(tag))
    for k, v in attrs.items():
        el.set(k.replace("__", ":"), str(v))
    return el


def cbhvr(parent, ids, spid, dur, attrs=None, additive=None, fill_hold=True):
    cb = E("p:cBhvr", parent)
    if additive:
        cb.set("additive", additive)
    ctn = E("p:cTn", cb, id=ids(), dur=dur)
    if fill_hold:
        ctn.set("fill", "hold")
    tgt = E("p:tgtEl", cb)
    E("p:spTgt", tgt, spid=spid)
    if attrs:
        al = E("p:attrNameLst", cb)
        for a in attrs:
            E("p:attrName", al).text = a
    return cb


def set_visible(parent, ids, spid):
    st = E("p:set", parent)
    cb = cbhvr(st, ids, spid, 1, ["style.visibility"])
    E("p:cond", E("p:stCondLst", cb.find(qn("p:cTn"))), delay="0")
    E("p:strVal", E("p:to", st), val="visible")


def anim_prop(parent, ids, spid, dur, attr, frm, to):
    an = E("p:anim", parent, calcmode="lin", valueType="num")
    cbhvr(an, ids, spid, dur, [attr], additive="base")
    tl = E("p:tavLst", an)
    for tm, v in (("0", frm), ("100000", to)):
        E("p:strVal", E("p:val", E("p:tav", tl, tm=tm)), val=v)


def effect_xml(ids, spid, a, node_type, subs, shape_name, slow=1.0):
    eff = a.get("effect", "fade")
    if eff in SUBSTITUTE:
        new, note = SUBSTITUTE[eff]
        subs.append({"shape": shape_name, "from": eff, "to": new, "note": note})
        eff = new
    # slow scales entrances/emphasis; looping effects (repeat set) keep an absolute dur
    scale = 1.0 if a.get("repeat") else slow
    dur = int(round(a.get("dur", 0.5) * scale * 1000))
    delay = int(a.get("delay", 0) * 1000)
    par = E("p:par")
    ctn = E("p:cTn", par, id=ids(), fill="hold", nodeType=node_type)
    if eff == "path":
        ctn.set("presetClass", "path"); ctn.set("presetID", "0"); ctn.set("presetSubtype", "0")
    else:
        ctn.set("presetClass", "entr"); ctn.set("grpId", "0")
    if a.get("repeat"):
        ctn.set("repeatCount", "indefinite" if a["repeat"] == "indefinite" else str(int(a["repeat"] * 1000)))
    if a.get("autorev"):
        ctn.set("autoRev", "1")
    E("p:cond", E("p:stCondLst", ctn), delay=delay)
    kids = E("p:childTnLst", ctn)
    if eff == "fade":
        ctn.set("presetID", "10"); ctn.set("presetSubtype", "0")
        set_visible(kids, ids, spid)
        ae = E("p:animEffect", kids, transition="in", filter="fade")
        cbhvr(ae, ids, spid, dur, fill_hold=False)
    elif eff == "float":  # フロートイン: fade + rise
        ctn.set("presetID", "42"); ctn.set("presetSubtype", "0")
        set_visible(kids, ids, spid)
        ae = E("p:animEffect", kids, transition="in", filter="fade")
        cbhvr(ae, ids, spid, dur, fill_hold=False)
        anim_prop(kids, ids, spid, dur, "ppt_x", "#ppt_x", "#ppt_x")
        anim_prop(kids, ids, spid, dur, "ppt_y", "#ppt_y+.1", "#ppt_y")
    elif eff == "fly":
        d = a.get("dir", "b")
        ctn.set("presetID", "2"); ctn.set("presetSubtype", str(FLY_DIR[d]))
        set_visible(kids, ids, spid)
        fx = {"l": "0-#ppt_w/2", "r": "1+#ppt_w/2"}.get(d, "#ppt_x")
        fy = {"t": "0-#ppt_h/2", "b": "1+#ppt_h/2"}.get(d, "#ppt_y")
        anim_prop(kids, ids, spid, dur, "ppt_x", fx, "#ppt_x")
        anim_prop(kids, ids, spid, dur, "ppt_y", fy, "#ppt_y")
    elif eff == "zoom":
        ctn.set("presetID", "53"); ctn.set("presetSubtype", "16")
        set_visible(kids, ids, spid)
        anim_prop(kids, ids, spid, dur, "ppt_w", "0", "#ppt_w")
        anim_prop(kids, ids, spid, dur, "ppt_h", "0", "#ppt_h")
        ae = E("p:animEffect", kids, transition="in", filter="fade")
        cbhvr(ae, ids, spid, dur, fill_hold=False)
    elif eff == "wipe":
        word, sub = WIPE_DIR[a.get("dir", "l")]
        ctn.set("presetID", "22"); ctn.set("presetSubtype", str(sub))
        set_visible(kids, ids, spid)
        ae = E("p:animEffect", kids, transition="in", filter=f"wipe({word})")
        cbhvr(ae, ids, spid, dur, fill_hold=False)
    elif eff == "path":
        am = E("p:animMotion", kids, origin="layout", path=a.get("path", "M 0 0 L 0.1 0 E"),
               pathEditMode="relative", ptsTypes="")
        cbhvr(am, ids, spid, dur, ["ppt_x", "ppt_y"])
        E("p:rCtr", am, x="0", y="0")
    else:
        raise ValueError(f"unknown effect: {eff}")
    return par, dur + delay


def build_timing(anims, ids_by_name, subs, slow=1.0):
    """anims: list of (shape_name, anim) in play order."""
    ids = Ids()
    timing = E("p:timing")
    root = E("p:cTn", E("p:par", E("p:tnLst", timing)), id="1", dur="indefinite",
             restart="never", nodeType="tmRoot")
    seq = E("p:seq", E("p:childTnLst", root), concurrent="1", nextAc="seek")
    main = E("p:cTn", seq, id="2", dur="indefinite", nodeType="mainSeq")
    main_kids = E("p:childTnLst", main)
    outer = inner = None
    inner_start = inner_len = 0
    for i, (name, a) in enumerate(anims):
        trig = a.get("trigger", "click" if i else "after")
        if outer is None or trig == "click":
            opar = E("p:par", main_kids)
            outer = E("p:cTn", opar, id=ids(), fill="hold")
            conds = E("p:stCondLst", outer)
            E("p:cond", conds, delay="indefinite")
            if i == 0 and trig != "click":
                c = E("p:cond", conds, evt="onBegin", delay="0")
                E("p:tn", c, val="2")
            outer_kids = E("p:childTnLst", outer)
            inner = None
            inner_start = inner_len = 0
        if inner is None or trig == "after":
            inner_start = inner_start + inner_len if inner is not None else 0
            inner_len = 0
            ipar = E("p:par", outer_kids)
            inner = E("p:cTn", ipar, id=ids(), fill="hold")
            E("p:cond", E("p:stCondLst", inner), delay=inner_start)
            inner_kids = E("p:childTnLst", inner)
        node = {"click": "clickEffect", "with": "withEffect", "after": "afterEffect"}[trig]
        par, length = effect_xml(ids, ids_by_name[name], a, node, subs, name, slow)
        inner_kids.append(par)
        if a.get("repeat") != "indefinite":
            inner_len = max(inner_len, length)
    prev = E("p:prevCondLst", seq)
    E("p:sldTgt", E("p:tgtEl", E("p:cond", prev, evt="onPrev", delay="0")))
    nxt = E("p:nextCondLst", seq)
    E("p:sldTgt", E("p:tgtEl", E("p:cond", nxt, evt="onNext", delay="0")))
    bld = E("p:bldLst", timing)
    seen = set()
    for name, a in anims:
        if a.get("effect") != "path" and name not in seen:
            seen.add(name)
            E("p:bldP", bld, spid=ids_by_name[name], grpId="0", animBg="1")
    if not len(bld):
        timing.remove(bld)
    return timing


def transition_xml(tr):
    kind = tr if isinstance(tr, str) else tr.get("type", "fade")
    dur = int((tr.get("dur", 1.5) if isinstance(tr, dict) else 1.5) * 1000)
    if kind == "morph":
        nsmap = {"mc": NS_MC, "p": NS_P, "p14": NS_P14, "p159": NS_P159}
        ac = etree.Element(f"{{{NS_MC}}}AlternateContent", nsmap=nsmap)
        ch = etree.SubElement(ac, f"{{{NS_MC}}}Choice", Requires="p159")
        t = etree.SubElement(ch, qn("p:transition"), spd="slow")
        t.set(f"{{{NS_P14}}}dur", str(dur))
        etree.SubElement(t, f"{{{NS_P159}}}morph", option="byObject")
        fb = etree.SubElement(ac, f"{{{NS_MC}}}Fallback")
        etree.SubElement(etree.SubElement(fb, qn("p:transition"), spd="slow"), qn("p:fade"))
        return ac
    t = etree.Element(qn("p:transition"), spd="med")
    etree.SubElement(t, qn("p:fade"))
    return t


def set_hyperlink_colour(prs, theme):
    """Write theme['link'] into the pptx theme's hyperlink colours so links stay readable."""
    link = theme.get("link")
    if not link:
        return
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    part = prs.slide_master.part.part_related_by(RT.THEME)
    root = etree.fromstring(part.blob)
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    for tag in ("hlink", "folHlink"):
        el = root.find(f".//a:clrScheme/a:{tag}", ns)
        if el is not None:
            for child in list(el):
                el.remove(child)
            etree.SubElement(el, qn("a:srgbClr")).set("val", link.lstrip("#").upper())
    part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


# ---------------------------------------------------------------------- main
def build(spec, out, report=None):
    deck = spec["deck"]
    deck["theme"] = resolve_theme(deck.get("theme"))
    deck.setdefault("fonts", {"latin": "Segoe UI", "ea": "Meiryo"})
    slow = float((deck.get("motion") or {}).get("slow", 1.0))
    prs = Presentation()
    prs.slide_width = Inches(deck.get("width", 13.333))
    prs.slide_height = Inches(deck.get("height", 7.5))
    set_hyperlink_colour(prs, deck["theme"])
    layout = prs.slide_layouts[6]
    subs = []
    for si, sd in enumerate(spec["slides"], 1):
        slide = prs.slides.add_slide(layout)
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(sd.get("bg", deck["theme"]["bg"]))
        ids_by_name, anims = {}, []
        for s in sd["shapes"]:
            if s["name"] in ids_by_name:
                raise ValueError(f"slide {si}: duplicate shape name {s['name']}")
            shp = add_shape(slide, s, deck)
            ids_by_name[s["name"]] = str(shp.shape_id)
            for a in ([s["anim"]] if isinstance(s.get("anim"), dict) else s.get("anim", [])):
                anims.append((s["name"], a))
        anims.sort(key=lambda na: na[1].get("order", 0))
        sld = slide._element
        anchor = sld.find(qn("p:clrMapOvr"))
        if sd.get("transition"):
            anchor.addnext(transition_xml(sd["transition"]))
            anchor = anchor.getnext()
        if anims:
            anchor.addnext(build_timing(anims, ids_by_name, subs, slow))
        if sd.get("notes"):
            slide.notes_slide.notes_text_frame.text = sd["notes"]
        for sub in subs:
            sub.setdefault("slide", si)
    prs.save(out)
    if report:
        Path(report).write_text(json.dumps(subs, ensure_ascii=False, indent=2), encoding="utf-8")
    return subs


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--report", help="write substitution list (JSON)")
    args = ap.parse_args()
    subs = build(load_spec(args.spec), args.out, args.report)
    print(f"wrote {args.out}")
    for s in subs:
        print(f"  substituted (slide {s['slide']}, {s['shape']}): {s['note']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

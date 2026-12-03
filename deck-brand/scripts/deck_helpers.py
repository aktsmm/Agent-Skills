"""python-pptx helpers for building a deck on a template or a reference deck.

Import from a build script:

    import sys
    sys.path.insert(0, r"<this skill's scripts folder>")
    from deck_helpers import *

Every helper clamps sizes (no negative EMU), takes colors as RGBColor objects and
writes the East-Asian typeface (a:ea) on every run so Japanese renders in the
template font.

Part of deck-brand. Author: yamapan (https://github.com/aktsmm),
license: CC BY-NC-SA 4.0.
"""
import copy
import re
import shutil
import uuid
import zipfile

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

P14_NS = "http://schemas.microsoft.com/office/powerpoint/2010/main"
SECTION_EXT_URI = "{521415D9-36F7-43E2-AB2F-B90AF26B5E84}"
MIN_EMU = 91440  # 0.1 inch

__all__ = [
    "clamp", "drop_slides", "remove_own_bg", "set_run_fonts", "add_text",
    "add_card", "add_source_line", "set_page_numbers", "set_sections", "rgb",
    "title_placeholder", "set_title", "remove_empty_placeholders", "scrub_core_properties",
    "drop_revision_parts", "scrub_package", "add_slide_number", "no_bullets",
]


def no_bullets(text_frame):
    """Turn off bullets inherited from a layout (e.g. title-slide metadata lines)."""
    for para in text_frame.paragraphs:
        p_pr = para._p.get_or_add_pPr()
        for tag in ("a:buChar", "a:buAutoNum", "a:buNone"):
            node = p_pr.find(qn(tag))
            if node is not None:
                p_pr.remove(node)
        bu_none = etree.Element(qn("a:buNone"))
        # schema order: ... bu* , tabLst, defRPr, extLst — insert before the first of those
        anchor = next((p_pr.find(qn(t)) for t in ("a:tabLst", "a:defRPr", "a:extLst") if p_pr.find(qn(t)) is not None), None)
        if anchor is not None:
            anchor.addprevious(bu_none)
        else:
            p_pr.append(bu_none)


def drop_revision_parts(prs):
    """Drop PowerPoint revision / change-tracking parts (changesInfo, revisionInfo).

    They can carry the reference deck's editing history and author identities.
    Call before prs.save()."""
    part = prs.part
    for r_id, rel in list(part.rels.items()):
        if re.search(r"changesInfo|revisionInfo", rel.reltype):
            part.drop_rel(r_id)


def scrub_package(path):
    """Post-save clean-up of docProps/app.xml: remove the stale list of slide titles
    (TitlesOfParts / HeadingPairs) and Company / Manager inherited from the reference.
    Rewrites the file in place — only ever call it on YOUR new output file."""
    tmp = str(path) + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "docProps/app.xml":
                xml = data.decode("utf-8")
                xml = re.sub(r"<HeadingPairs>.*?</HeadingPairs>", "", xml, flags=re.S)
                xml = re.sub(r"<TitlesOfParts>.*?</TitlesOfParts>", "", xml, flags=re.S)
                xml = re.sub(r"<(Company|Manager)>[^<]*</\1>", r"<\1></\1>", xml)
                # stale statistics from the reference deck (PowerPoint recomputes them on save)
                xml = re.sub(r"<(TotalTime|Words|Paragraphs|Slides|Notes|HiddenSlides|MMClips)>[^<]*</\1>", "", xml)
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp, path)


def add_slide_number(slide):
    """Copy the layout's slide-number placeholder onto the slide (python-pptx's add_slide
    does not clone it). The <a:fld type="slidenum"> field shows the real number in
    PowerPoint. Returns the new shape element or None if the layout has none."""
    for ph in slide.slide_layout.placeholders:
        if ph.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER:
            el = copy.deepcopy(ph._element)
            slide.shapes._spTree.append(el)
            return el
    return None


def scrub_core_properties(prs, author="", title=""):
    """Clear author / company-ish metadata inherited from the reference deck."""
    cp = prs.core_properties
    cp.author = author
    cp.last_modified_by = author
    cp.title = title
    cp.subject = ""
    cp.keywords = ""
    cp.comments = ""
    cp.category = ""

TITLE_TYPES = (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE)


def title_placeholder(slide):
    """Title placeholder by TYPE. slide.shapes.title only finds idx 0, and many
    corporate templates give the title a different idx (e.g. 10)."""
    for ph in slide.placeholders:
        if ph.placeholder_format.type in TITLE_TYPES:
            return ph
    return None


def set_title(slide, text, ea=None, latin=None):
    """Write the title into the layout's title placeholder (inherits master style)."""
    ph = title_placeholder(slide)
    if ph is None:
        raise ValueError("layout has no title placeholder; use add_text instead")
    ph.text_frame.text = text
    for para in ph.text_frame.paragraphs:
        for run in para.runs:
            set_run_fonts(run, latin=latin, ea=ea)
    return ph


def remove_empty_placeholders(slide, keep_title=True):
    """Delete empty placeholders the layout cloned onto the slide."""
    for ph in list(slide.placeholders):
        if keep_title and ph.placeholder_format.type in TITLE_TYPES:
            continue
        if ph.has_text_frame and not ph.text_frame.text.strip():
            ph._element.getparent().remove(ph._element)


def rgb(hex_str):
    """'1F4E79' -> RGBColor. Use this instead of passing hex strings to python-pptx."""
    return RGBColor.from_string(hex_str.lstrip("#").upper())


def clamp(value, minimum=MIN_EMU):
    """Never hand python-pptx a negative/zero width or height."""
    return Emu(max(int(minimum), int(value)))


def drop_slides(prs, keep_positions=()):
    """Remove every slide whose 1-based position is not in keep_positions.

    Removes the sldId from sldIdLst AND drops the relationship, so no orphan
    slide parts stay in the package.
    """
    sld_id_lst = prs.slides._sldIdLst
    for pos, sld_id in reversed(list(enumerate(list(sld_id_lst), start=1))):
        if pos in keep_positions:
            continue
        r_id = sld_id.get(qn("r:id"))
        sld_id_lst.remove(sld_id)
        prs.part.drop_rel(r_id)


def remove_own_bg(slide):
    """Delete a slide-level <p:bg> so the layout/master background shows through."""
    c_sld = slide._element.find(qn("p:cSld"))
    bg = c_sld.find(qn("p:bg")) if c_sld is not None else None
    if bg is not None:
        c_sld.remove(bg)


def set_run_fonts(run, latin=None, ea=None, size=None, bold=None, color=None):
    """Set Latin + East-Asian (+ complex script) typefaces on one run."""
    font = run.font
    if latin:
        font.name = latin
    if size is not None:
        font.size = Pt(size)
    if bold is not None:
        font.bold = bold
    if color is not None:
        font.color.rgb = color if isinstance(color, RGBColor) else rgb(color)
    if ea:
        r_pr = run._r.get_or_add_rPr()
        for tag in ("a:ea", "a:cs"):
            node = r_pr.find(qn(tag))
            if node is None:
                node = etree.SubElement(r_pr, qn(tag))
            node.set("typeface", ea)
        # Schema order inside rPr is ... solidFill ... latin, ea, cs ...
        anchor = r_pr.find(qn("a:latin"))
        if anchor is not None:
            ea_node, cs_node = r_pr.find(qn("a:ea")), r_pr.find(qn("a:cs"))
            r_pr.remove(ea_node)
            r_pr.remove(cs_node)
            anchor.addnext(ea_node)
            ea_node.addnext(cs_node)
        else:
            # no latin: ea/cs must still come after any fill element
            for tag in ("a:ea", "a:cs"):
                node = r_pr.find(qn(tag))
                r_pr.remove(node)
                r_pr.append(node)


def add_text(slide, left, top, width, height, text, *, size=14, bold=False,
             color=RGBColor(0x33, 0x33, 0x33), latin=None, ea=None, align=None):
    """Text box with clamped size; one paragraph per line of text."""
    box = slide.shapes.add_textbox(Emu(left), Emu(top), clamp(width), clamp(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(str(text).split("\n")):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if align is not None:
            para.alignment = align
        run = para.add_run()
        run.text = line
        set_run_fonts(run, latin=latin, ea=ea, size=size, bold=bold, color=color)
    return box


def add_card(slide, left, top, width, height, title, body, *, accent, fill=RGBColor(0xFF, 0xFF, 0xFF),
             latin=None, ea=None, title_size=16, body_size=12, text_color=RGBColor(0x33, 0x33, 0x33)):
    """Rounded card + top accent bar + title + body, all dimensions clamped."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(left), Emu(top), clamp(width), clamp(height))
    card.fill.solid()
    card.fill.fore_color.rgb = fill
    card.line.color.rgb = accent
    card.adjustments[0] = 0.06
    inset = int(min(width, height) * 0.06)  # keep the accent bar inside the rounded corners
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(left + inset), Emu(top), clamp(width - 2 * inset), Emu(60000))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    pad = 150000
    title_h = max(200000, min(420000, height - 200000))
    add_text(slide, left + pad, top + 110000, width - 2 * pad, title_h, title,
             size=title_size, bold=True, color=text_color, latin=latin, ea=ea)
    body_top = top + 110000 + title_h
    body_h = max(150000, top + height - body_top - 100000)
    add_text(slide, left + pad, body_top, width - 2 * pad, body_h, body,
             size=body_size, color=text_color, latin=latin, ea=ea)
    return card


def add_source_line(slide, prs, text, *, latin=None, ea=None, size=10,
                    color=RGBColor(0x6E, 0x6E, 0x6E), bottom_margin=420000):
    """'Source: ...' line just above the footer area.

    Pass color= one of the template's own muted colours (from inspect_reference /
    the rendered master) so the source line does not add an extra colour."""
    left = 457200
    top = prs.slide_height - bottom_margin
    label = text if text.startswith(("Source", "出典")) else f"Source: {text}"
    return add_text(slide, left, top, prs.slide_width - 2 * left, 260000, label,
                    size=size, color=color, latin=latin, ea=ea)


def set_page_numbers(prs, writer, skip_first=True):
    """Call writer(slide, number) using ABSOLUTE positions (hidden slides included)."""
    for idx, slide in enumerate(prs.slides, start=1):
        if skip_first and idx == 1:
            continue
        writer(slide, idx)


def set_sections(prs, sections):
    """Replace the deck's p14 sections.

    sections: list of (name, [1-based slide positions]). Names are set as XML
    attributes through lxml, so '&', '<', '>' are escaped automatically — pass
    the plain name ("Customize & Collaborate"), never a pre-escaped one.
    Other <p:ext> entries in the presentation extLst are preserved.
    """
    slide_ids = [str(s.slide_id) for s in prs.slides]
    pres = prs.part._element
    ext_lst = pres.find(qn("p:extLst"))
    if ext_lst is None:
        ext_lst = etree.SubElement(pres, qn("p:extLst"))
    for ext in list(ext_lst):
        if ext.get("uri") == SECTION_EXT_URI:
            ext_lst.remove(ext)
    ext = etree.Element(qn("p:ext"))
    ext.set("uri", SECTION_EXT_URI)
    ext_lst.insert(0, ext)
    sec_lst = etree.SubElement(ext, f"{{{P14_NS}}}sectionLst", nsmap={"p14": P14_NS})
    seen = set()
    for name, positions in sections:
        sec = etree.SubElement(sec_lst, f"{{{P14_NS}}}section")
        sec.set("name", name)
        sec.set("id", "{" + str(uuid.uuid4()).upper() + "}")
        ids = etree.SubElement(sec, f"{{{P14_NS}}}sldIdLst")
        for pos in positions:
            if pos < 1 or pos > len(slide_ids):
                raise ValueError(f"section {name!r}: slide position {pos} out of range 1..{len(slide_ids)}")
            if pos in seen:
                raise ValueError(f"slide position {pos} appears in more than one section")
            seen.add(pos)
            node = etree.SubElement(ids, f"{{{P14_NS}}}sldId")
            node.set("id", slide_ids[pos - 1])
    missing = set(range(1, len(slide_ids) + 1)) - seen
    if missing:
        raise ValueError(f"slides not assigned to any section: {sorted(missing)}")

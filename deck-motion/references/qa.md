# QA for the motion pptx (step 5)

Run checks 1–3, then the link audit (4). None of them plays the animations, so the XML check is what proves they exist.
Review in the **chosen theme**: a layout that reads well on dark can fail on light (thin grey text,
faint outlines, a strong dot wave behind text), and the reverse.

```bash
# 1. Structure + animation/Morph XML per slide (reloads in python-pptx, parses every slide)
python <skill>/scripts/check_motion_pptx.py working/<deck>/deck.pptx
#    → per slide: transition (morph/other/none), effect count, looping count, shared !! names,
#      missing spid targets, Japanese runs without a:ea, min_contrast per slide.  Exit 1 on any FAIL.
#    → WARN lines = text below 4.5:1 (or < 3:1 for ≥ 28 pt) against its shape fill / the card
#      under it / the slide bg (links: theme hyperlink colour). WARN does not fail, but fix it.
#    → link WARNs: URL / domain / @handle text without a link, non-link text in the link colour,
#      blue bold kicker/label/heading on a slide that has a link (see 4. Link audit)

# 2. Layout render (LibreOffice draws the final state of every slide; no motion, no Morph)
soffice --headless --convert-to pdf --outdir working/<deck>/render working/<deck>/deck.pptx
pdftoppm -r 60 -png working/<deck>/render/deck.pdf working/<deck>/render/s
#    → view the PNGs in the chosen theme: overflow, wrapping of Japanese words, readability of
#      muted text and links, card outlines visible on light bg, dot wave not competing with text

# 3. Optional OOXML schema check, if your environment ships a validator (otherwise skip)
```

## 4. Link audit (final step — both routes, also step 5H)

Rule: every URL, domain (github.com/…, aka.ms/…, gh-cug.connpass.com), source item and SNS handle
(X `@handle` → `https://x.com/<handle>`) has a link; nothing else does, and nothing but a link is in
the link colour. Run this on the generated `deck.html` (args: the HTML file, the theme's `link` hex)
and **show the user both lists — (a) every link with its href, (b) link-looking text without a
link — plus (c) non-link text coloured with the link colour**:

```python
# python link_audit.py working/<deck>/deck.html 0969DA   (paste into a scratch file under working/)
import html, re, sys
from html.parser import HTMLParser
src = open(sys.argv[1], encoding="utf-8").read()            # working/<deck>/deck.html
LINK = (sys.argv[2] if len(sys.argv) > 2 else "0969DA").lstrip("#")  # the theme's link token

class A(HTMLParser):                                         # (a) every <a>: text -> href
    def __init__(self):
        super().__init__(); self.cur, self.links = None, []
    def handle_starttag(self, tag, attrs):
        if tag == "a": self.cur = [dict(attrs).get("href", ""), ""]
    def handle_data(self, data):
        if self.cur: self.cur[1] += data
    def handle_endtag(self, tag):
        if tag == "a" and self.cur: self.links.append(self.cur); self.cur = None
p = A(); p.feed(src)
print("(a) links:")
for href, text in p.links: print(f"  {' '.join(text.split())!r} -> {href}")

body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", src)  # (b) link-looking text with no link
body = re.sub(r"(?is)<a\b.*?</a>", " ", body)               # drop text that already has a link
text = html.unescape(re.sub(r"<[^>]+>", " ", body))
text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", " ", text, flags=re.A)  # e-mail is not a handle
print("(b) URL / domain / @handle without a link:")
for pat in (r"https?://[\w./%?=&#~+:@!*'()-]+", r"(?<![\w.])@[A-Za-z0-9_]{3,}",
            r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|ms|jp|io|dev)\b(?:/[\w./%?=&#~+-]*)?"):
    for m in re.findall(pat, text, flags=re.I | re.A): print("  ", m)
    text = re.sub(pat, " ", text, flags=re.I | re.A)        # report a URL once, not again as a domain

print("(c) non-link text in the link colour:")                # CSS rules + inline styles
css = " ".join(re.findall(r"(?is)<style\b[^>]*>(.*?)</style>", src))
for sel, decl in re.findall(r"([^{}]+)\{([^}]*)\}", css):
    if re.search(rf"(?<![-\w])color\s*:\s*(var\(--link\)|#{LINK})", decl, re.I) \
            and not re.search(r"(^|[\s>+~,])a(?=$|[\s:.\[#])", sel.strip()):
        print(f"  CSS {sel.strip()} {{{decl.strip()}}}")
for tag, style in re.findall(r"(?is)<(\w+)[^>]*\sstyle=\"([^\"]*)\"", src):
    if tag.lower() != "a" and re.search(rf"(?<![-\w])color\s*:\s*(var\(--link\)|#{LINK})", style, re.I):
        print(f"  <{tag} style=\"{style}\">")
```

Fix every (b) and (c) item (add the `<a href>`; recolour to `--text` / `--emph`), re-run, then show
the lists again. For the .pptx, `check_motion_pptx.py` prints the same three checks as WARNs
(`link missing`, `not a link but in the link colour`, `blue bold label/heading … on a slide with a
link`) — fix them in the scene spec and rebuild.

On a Windows/Mac machine with PowerPoint, the user should do the final check of motion and Morph
in Slide Show mode — say so in the delivery message.

## Common fixes

| Symptom | Fix |
|---|---|
| Morph slide "shares no !! name" | give the persistent object the same `!!name` on both slides |
| Japanese word breaks mid-word in a shape | widen the shape, reduce size, or split with `paragraphs` |
| Text overflows card | shorten text (move detail to notes) before shrinking font below 16 pt |
| Effect targets missing spid | shape was renamed/removed after timing was built — rebuild from spec |
| Contrast WARN | use the theme token for that role (text / muted / accent) instead of a hard-coded hex; on a custom palette darken (light bg) or lighten (dark bg) the colour and re-run `check_theme_contrast.py` |
| Colours from another theme left in the spec | every hex in the spec should be one of the chosen theme's tokens — search the spec for the old values |
| Link WARN / audit item (b) | add the link (`link` on the run / `<a href>`); X `@handle` → `https://x.com/<handle>` |
| Link WARN / audit item (c), blue label next to a link | recolour to `text` or `emph` (keyword emphasis = `emph`, bold, no underline) |
| `ERROR: deck.theme is missing` | step 0 was skipped — ask the user, then set `deck.theme` |

"""Strip a report PPTX template down to masters, layouts and themes (no slides, no personal metadata).

Usage: python sanitize_template.py --source old.pptx --output assets/template.pptx.dat

Removes every slide and notes slide, change-tracking and sensitivity-label parts, custom XML,
thumbnails and slide sections, then rewrites the document properties with neutral values. Run
scan_leaks.py on the result before committing it.
"""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
import sys

from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from briefkit.pptx_out import check_template_readable  # noqa: E402

NEUTRAL_AUTHOR = "azure-brief-report"
DROPPED_PART_PATTERNS = (
    r"ppt/changesInfos/.+",
    r"docMetadata/.+",
    r"customXml/.+",
    r"docProps/thumbnail\..+",
    r"ppt/commentAuthors\.xml",
    r"ppt/comments/.+",
    r"ppt/tags/.+",
)
MINIMAL_APP_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
    "<Application>Microsoft Office PowerPoint</Application><Slides>0</Slides></Properties>"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def strip_slides_and_metadata(source: Path, target: Path) -> None:
    check_template_readable(source)
    presentation = Presentation(str(source))
    for slide_id in list(presentation.slides._sldIdLst):
        presentation.part.drop_rel(slide_id.rId)
        presentation.slides._sldIdLst.remove(slide_id)
    core = presentation.core_properties
    for field in ("title", "subject", "keywords", "comments", "category", "content_status", "identifier", "language", "version"):
        setattr(core, field, "")
    core.author = NEUTRAL_AUTHOR
    core.last_modified_by = NEUTRAL_AUTHOR
    fixed = datetime(2000, 1, 1)
    core.created = fixed
    core.modified = fixed
    core.revision = 1
    presentation.save(str(target))


def is_dropped(name: str) -> bool:
    return any(re.fullmatch(pattern, name) for pattern in DROPPED_PART_PATTERNS)


def prune_package(source: Path, target: Path) -> list[str]:
    removed: list[str] = []
    with zipfile.ZipFile(source) as archive, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as output:
        names = archive.namelist()
        removed = [name for name in names if is_dropped(name)]
        for name in names:
            if name.endswith("/") or name in removed:
                continue
            data = archive.read(name)
            if name == "docProps/app.xml":
                data = MINIMAL_APP_XML.encode("utf-8")
            elif name == "[Content_Types].xml":
                text = data.decode("utf-8")
                for dropped in removed:
                    text = re.sub(rf'<Override[^>]*PartName="/{re.escape(dropped)}"[^>]*/>', "", text)
                data = text.encode("utf-8")
            elif name.endswith(".rels"):
                text = data.decode("utf-8")
                for dropped in removed:
                    base = dropped.rsplit("/", 1)[-1]
                    text = re.sub(rf'<Relationship[^>]*Target="[^"]*{re.escape(base)}"[^>]*/>', "", text)
                data = text.encode("utf-8")
            elif name == "ppt/presentation.xml":
                text = data.decode("utf-8")
                text = re.sub(r'<p:ext uri="\{[0-9A-Fa-f-]{36}\}">\s*<p14:sectionLst.*?</p:ext>', "", text, flags=re.DOTALL)
                data = text.encode("utf-8")
            output.writestr(name, data)
    return removed


def main() -> int:
    args = parse_args()
    try:
        check_template_readable(args.source)
    except (ValueError, FileNotFoundError) as error:
        print(f"sanitize_template: {error}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as directory:
        stripped = Path(directory) / "stripped.pptx"
        strip_slides_and_metadata(args.source, stripped)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        pruned = Path(directory) / "pruned.pptx"
        removed = prune_package(stripped, pruned)
        shutil.copyfile(pruned, args.output)
    Presentation(str(args.output))  # the result must still open
    print(f"sanitize_template: wrote {args.output} (removed parts: {len(removed)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

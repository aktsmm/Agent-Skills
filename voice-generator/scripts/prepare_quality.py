"""Install verified local Japanese QA assets. No downloads or changes to site-packages."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import zipfile

RUNTIME = "quality-v1"
FILES = {
    "model.safetensors": "219088aad8b256ccb89938b31d468effb6c8bb5c3d954edd7d9ab29ec54c393a",
    "config.json": "6806052aecabf92d91cf970e0e14d972be17d0eeb97e07a6cd7eb05bd87051ea",
    "Janome-0.5.0-py2.py3-none-any.whl": "d098670394a77881ce2f6b7d696c0ea5ff74c0c8cf74a8a882159ec82c0e6dc7",
}
SOURCE_HASH = "02e8a0af2d010e46187b154c70100df33be0b1567cba7b1e8a31118eb27456c9"


def install(src, root):
    dest = root / "models" / RUNTIME
    if dest.exists() or dest.resolve() != dest.absolute() or any((p / ".git").exists() for p in dest.parents):
        raise ValueError("Use a new, unlinked private runtime outside Git")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / RUNTIME
        folder.mkdir()
        for name, digest in FILES.items():
            target = folder / name
            shutil.copyfile(src / name, target)
            with target.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError(f"Check SHA-256 of {name}")
            if name.endswith(".whl"):
                with zipfile.ZipFile(target) as wheel:
                    wheel.extractall(folder)
                target.unlink()
        with zipfile.ZipFile(src / "source.zip") as archive:
            files = {p.filename.split("/", 1)[1]: archive.read(p) for p in archive.infolist()
                     if p.file_size < 200000 and (p.filename.endswith("/LICENSE")
                     or "/src/chibi_asr_v2/" in p.filename and p.filename.endswith(".py"))}
        data = b"".join(k.encode()+b"\0"+files[k] for k in sorted(files))
        if hashlib.sha256(data).hexdigest() != SOURCE_HASH:
            raise ValueError("Check chibi-asr-v2 archive revision")
        for name, content in files.items():
            path = folder / name.removeprefix("src/")
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content)
        folder.rename(dest)
    print("Installed", RUNTIME)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    install(parser.parse_args().source, Path.home() / ".voice-generator")

"""Install a verified offline snapshot into private storage. Never fetch during speech synthesis."""
import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

UPSTREAM = "671c62b078acc6477662488d12da8e5814029e45"
CODEC = "414c20785fc3a28373073ea8ef7a1316eeeaca6e"
ARCHIVE = "52FE89DFF4E41C344BC9C448296B62CEEDDA7AF0A4919914F9D647235E5D5BDB"
DAC = {
    "dacvae/model/dacvae.py": "45A0C2223742702F86274123AED29E58AC285371ED5EB639C216D3B9F9479EA8",
    "dacvae/nn/layers.py": "AA2217A701D9EC60753D97824D8593D63435618153AD38A53FB67DC17FDED83B",
    "dacvae/nn/bottleneck.py": "FD06E50F35F839E03E4FDC1F08E4685F284A47E1DBE8380E2FD6F88DDB05480D",
    "dacvae/nn/quantize.py": "35B715F91ED727D38F4B424729878B9D3BFC8BA5FE93110F8AB6671062E8D9BB",
    "LICENSE": "3DDF9BE5C28FE27DAD143A5DC76EEA25222AD1DD68934A047064E56ED2FA40C5",
}
MODELS = {
    "irodori": ("Irodori-TTS-v5-Small", "041d283300abd513046421c706165700e0b2c1dd",
                "2F586748437A555F8D319B4C9B80C17563A50542715A6565AC351022C35BA718"),
    "pdd": ("Irodori-TTS-v5-Small-PDD-4step", "a18e2a2f21398e3b870af86110804d551a6d216c",
            "D012100123A4AC959A6911D3137A015A8DFFD00D639E0E6050193442F96A6DDD"),
}
TOKENIZER = {
    "tokenizer/tokenizer_config.json": "F099107FDE98D0C2D77A759F0F0212AE941AE2C55251BE1F95147E0D0A9DC877",
    "tokenizer/tokenizer.json": "49DB3A9C8FD42D33E573900414A3533867BA50119853CEA8EFECA9C451B2D785",
}
WEIGHTS = "DB120339C5EE7ECA1912CDF29BC612B947A0808E69C3CEBFB4936B45A762C1D5"
RUNTIME = "irodori-v5-671c62b"


def assets():
    yield "weights.pth", WEIGHTS
    for folder, _, digest in MODELS.values():
        yield folder + "/model.safetensors", digest
        for path, expected in TOKENIZER.items():
            yield folder + "/" + path, expected


def verify(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest().upper() != expected:
            raise ValueError(f"Checksum mismatch: {path.name}")


def prepare(source, codec, root):
    target = root / RUNTIME
    if root.resolve() != root.absolute() or target.exists() or target.is_symlink():
        raise ValueError("Use a new private runtime directory")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / RUNTIME
        stage.mkdir()
        archive = source / "src.zip"
        verify(archive, ARCHIVE)
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                rel = name.removeprefix(f"Irodori-TTS-{UPSTREAM}/")
                if rel == "LICENSE" or rel.startswith("irodori_tts/") and rel.endswith(".py"):
                    dest = stage / rel
                    if not dest.resolve().is_relative_to(stage):
                        raise ValueError("Unexpected archive path")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(name))
        # Use only the inference layers. Avoid optional training/file compression imports.
        for name, digest in DAC.items():
            dest = stage / ("dacvae/LICENSE" if name == "LICENSE" else name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(codec / name, dest)
            verify(dest, digest)
        package = stage / "dacvae"
        for folder in ("model", "nn"):
            (package / folder / "__init__.py").touch()
        (package / "__init__.py").write_text("from .model.dacvae import DACVAE\n", encoding="utf8")
        module = package / "model/dacvae.py"
        code = module.read_text(encoding="utf8").replace(
            "from audiotools.ml import BaseModel", "# Modified for inference only\nfrom irodori_backend import BaseModel, CodecMixin"
        ).replace("from .base import CodecMixin", "")
        module.write_text(code, encoding="utf8")
        for name, digest in assets():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, dest)
            verify(dest, digest)
        if not (stage / "irodori_tts/inference_runtime.py").is_file():
            raise ValueError("Missing inference runtime")
        stage.rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--codec", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root = Path.home() / ".voice-generator" / "models"
    if args.apply:
        if not args.source or not args.codec:
            parser.error("Supply --source and --codec")
        prepare(args.source, args.codec, root)
    else:
        for path, digest in assets():
            verify(root / RUNTIME / path, digest)
    print("Irodori weights and tokenizers verified.")

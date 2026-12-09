"""Inventory or package the reviewed project and explicit portable large assets."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "DEVICE_TRANSFER_MANIFEST.json"
ARCHIVE = ROOT / "transfer/smart-expense-classifier-device-transfer-20261209.zip"


def digest(handle):
    result = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        result.update(block)
    return result.hexdigest()


def inventory():
    result = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT)
    names = set(result.decode("utf-8").split("\0")) - {"", MANIFEST.name}
    for folder in ["data/scaled", "models/archive"]:
        names.update(p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*") if p.is_file())
    names.update([
        "models/semantic_encoder/model_quantized.onnx", "models/semantic_encoder/tokenizer.json",
        "mobile/build/app/outputs/flutter-apk/app-release.apk",
    ])
    for name in ["mobile/android/gradlew", "mobile/android/gradlew.bat",
                 "mobile/android/gradle/wrapper/gradle-wrapper.jar"]:
        if (ROOT / name).is_file():
            names.add(name)
    records = []
    for name in sorted(names):
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Inventory path escapes project root")
        if not path.is_file():
            raise FileNotFoundError(name)
        with path.open("rb") as handle:
            sha256 = digest(handle)
        core = ((name.startswith("models/") and "/archive/" not in name and path.suffix == ".joblib")
                or name.startswith("mobile/assets/"))
        records.append({"path": name, "bytes": path.stat().st_size, "sha256": sha256, "core": core})
    manifest = {"snapshot_date": "2026-12-09", "repository": "https://github.com/Abbasswork-alt/smart-expense-classifier",
                "git_head_at_inventory": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
                "scope": "Exact working-file snapshot plus explicit portable large assets; no Git history or environment.",
                "excluded": [".git", ".venv", "SDK/build caches except release APK/wrapper", "credentials/signing keys",
                             "transfer packages", "temporary logs", "unrelated personal resume outputs"],
                "files": records, "total_payload_bytes": sum(x["bytes"] for x in records)}
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"manifest_files": len(records), "payload_bytes": manifest["total_payload_bytes"]}))


def archive():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if ARCHIVE.exists():
        raise FileExistsError(f"Preserve the existing archive before creating another: {ARCHIVE}")
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as package:
        for record in manifest["files"]:
            path = ROOT / record["path"]
            with path.open("rb") as handle:
                if digest(handle) != record["sha256"]:
                    raise ValueError(f"Changed since inventory: {record['path']}")
            compression = zipfile.ZIP_STORED if path.suffix.lower() in {".zip", ".apk", ".joblib", ".docx"} else zipfile.ZIP_DEFLATED
            package.write(path, record["path"], compress_type=compression)
        package.write(MANIFEST, MANIFEST.name)
    with zipfile.ZipFile(ARCHIVE) as package:
        expected = {r["path"] for r in manifest["files"]} | {MANIFEST.name}
        if set(package.namelist()) != expected:
            raise ValueError("Archive entry inventory differs")
        for record in manifest["files"]:
            with package.open(record["path"]) as handle:
                if digest(handle) != record["sha256"]:
                    raise ValueError(f"Archive hash differs: {record['path']}")
        if package.read(MANIFEST.name) != MANIFEST.read_bytes():
            raise ValueError("Archived manifest differs")
    with ARCHIVE.open("rb") as handle:
        sha256 = digest(handle)
    metadata = {"archive": ARCHIVE.name, "bytes": ARCHIVE.stat().st_size, "sha256": sha256,
                "verified_payload_files": len(manifest["files"]), "all_entry_sha256_verified": True,
                "git_head_when_packaged": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()}
    (ARCHIVE.parent / "DELIVERY.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    (ARCHIVE.parent / (ARCHIVE.name + ".sha256")).write_text(f"{sha256}  {ARCHIVE.name}\n", encoding="ascii")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true", help="Package the existing reviewed manifest and verify all entry hashes.")
    args = parser.parse_args()
    archive() if args.archive else inventory()

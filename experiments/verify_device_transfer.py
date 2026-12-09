"""Verify the delivered snapshot without third-party Python packages."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--core-only", action="store_true", help="Check core tracked model binaries/mobile assets only.")
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = json.loads((root / "DEVICE_TRANSFER_MANIFEST.json").read_text(encoding="utf-8"))
    missing, mismatched = [], []
    checked = 0
    for record in manifest["files"]:
        if args.core_only and not record["core"]:
            continue
        path = (root / record["path"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Manifest path escapes the project root")
        if not path.is_file():
            missing.append(record["path"])
            continue
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        checked += 1
        if path.stat().st_size != record["bytes"] or digest.hexdigest() != record["sha256"]:
            mismatched.append(record["path"])
    passed = not missing and not mismatched and checked > 0
    print(json.dumps({"passed": passed, "scope": "core" if args.core_only else "complete snapshot",
                      "checked_files": checked, "missing": missing, "mismatched": mismatched}, indent=2))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()

"""Validate retrieval inputs and inventory Dutchman offline bundles."""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path
import zipfile

URL = re.compile(r"https://cad\.onshape\.com/documents/[0-9a-f]{24}/[wv]/[0-9a-f]{24}/e/[0-9a-f]{24}", re.ASCII)
IMAGE = re.compile(r"ghcr\.io/dutchman-cad/dutchman@sha256:[0-9a-f]{64}", re.ASCII)


def validate_url(value):
    if not URL.fullmatch(value):
        raise ValueError("Expected canonical Onshape workspace/version tab URL")
    return value


def validate_image(value):
    if not IMAGE.fullmatch(value):
        raise ValueError("Expected reviewed Dutchman image digest")
    return value


def inventory(path):
    path = Path(path)
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or "manifest.json" not in names:
            raise ValueError("Invalid bundle archive")
        if any(n.startswith("/") or "\\" in n or ".." in n.split("/") for n in names):
            raise ValueError("Unsafe bundle member")
        manifest = json.loads(archive.read("manifest.json"))
        if not isinstance(manifest, dict):
            raise ValueError("Invalid bundle manifest")
        studios = []
        for name in sorted(names):
            if not re.fullmatch(r"partstudios/[^/]+/features\.json", name):
                continue
            payload = json.loads(archive.read(name))
            if not isinstance(payload, dict) or not isinstance(payload.get("features"), list):
                raise ValueError("Unexpected feature response")
            counts = collections.Counter()
            for item in payload["features"]:
                if not isinstance(item, dict):
                    raise ValueError("Unexpected feature item")
                message = item.get("message", item)
                if not isinstance(message, dict):
                    raise ValueError("Unexpected feature message")
                kind = message.get("featureType", "unknown")
                counts[str(kind)] += 1
            studios.append({"feature_count": sum(counts.values()), "feature_types": dict(sorted(counts.items()))})
        return {
            "sha256": digest,
            "bytes": path.stat().st_size,
            "members": len(names),
            "part_studios": studios,
            "step_files": sum(n.lower().endswith((".step", ".stp")) for n in names),
            "note": "Raw response inventory, not verified feature conversion",
        }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("validate-url", "validate-image"):
        sub.add_parser(name).add_argument("value")
    p = sub.add_parser("inventory")
    p.add_argument("bundle", type=Path)
    p.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "validate-url":
        validate_url(args.value)
    elif args.command == "validate-image":
        validate_image(args.value)
    else:
        args.output.write_text(json.dumps(inventory(args.bundle), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

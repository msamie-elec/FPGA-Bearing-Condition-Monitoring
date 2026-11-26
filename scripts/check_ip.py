from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / "ip/SOURCE_MANIFEST.json").read_text())
for name, expected in manifest["files"].items():
    data = (root / name).read_bytes()
    actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if actual != expected:
        raise SystemExit(f"IP integrity FAIL: {name}")
print(f"IP integrity PASS: {len(manifest['files'])} upstream Git blobs")

from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / 'ip/SOURCE_MANIFEST.json').read_text())
revision_path = root / 'ip/LOCAL_REVISION.json'
local = json.loads(revision_path.read_text())['files'] if revision_path.exists() else {}
assert set(local) <= set(manifest['files'])
def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
for name, expected in manifest['files'].items():
    data = (root / name).read_bytes()
    if name in local:
        entry = local[name]
        if entry['upstream_blob'] != expected or blob(data) != entry['local_blob']:
            raise SystemExit(f'IP local integrity FAIL: {name}')
        # Verify the exact upstream blob by reversing the documented edits.
        for edit in reversed(entry['edits']):
            before, after = edit['before'].encode(), edit['after'].encode()
            if data.count(after) != 1:
                raise SystemExit(f'IP patch ambiguous: {name}')
            data = data.replace(after, before, 1)
    if blob(data) != expected:
        raise SystemExit(f'IP integrity FAIL: {name}')
print(f'IP integrity PASS: {len(manifest["files"])-len(local)} exact upstream Git blobs, {len(local)} verified local revisions')

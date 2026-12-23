#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/watchdog"
git -C "${1:-../watchdog}" archive 48fc4f82fd896412686ef2c9815f9384932add7c | tar -C "$tmp/watchdog" -xf -
cp control.go Makefile start Dockerfile .dockerignore "$tmp/"
docker build -t yafuzzer-control:check "$tmp/"
timeout 45 docker run --pull=never --rm --read-only --network none --cap-drop ALL --security-opt no-new-privileges --tmpfs /work:rw,noexec,nosuid,size=8m,uid=65534,gid=65534 yafuzzer-control:check >"$tmp/output"
python3 - "$tmp/output" <<'PY'
import base64, json, pathlib, sys
rows = pathlib.Path(sys.argv[1]).read_bytes().splitlines()
assert len(rows) == 5 and rows[-1] == b"END"
records = [base64.b64decode(x, validate=True) for x in rows[:4]]
assert b'#42 DONE' in records[2]
assert json.loads(records[3])['outcome'] == 'completed'
print('Offline control completed, synthetic observation verified')
PY

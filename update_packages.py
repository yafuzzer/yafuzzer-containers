"""Refresh only direct Debian version pins, using signed trixie indexes."""
from pathlib import Path
import re
import subprocess

BASE = ("make", "ca-certificates")
ARCHES = ("amd64", "arm64")
PIN = re.compile(r"([a-z0-9][a-z0-9+.-]*)=([0-9][a-zA-Z0-9+.:~-]*)")
QUERY = """
set -eu
export LC_ALL=C
dpkg --add-architecture arm64
apt-get -qq -o APT::Update::Error-Mode=any update >&2
for name do
    value=$(apt-cache policy "$name" | awk '/Candidate:/ {print $2}')
    printf '%s=%s\\n' "$name" "$value"
done
"""


def update(root, query):
    dockerfile = root / "Dockerfile"
    text = dockerfile.read_text()
    image = re.search(r"^FROM (debian:trixie-slim@sha256:[a-f0-9]{64}) AS base$", text, re.M)[1]
    pins = {}
    wanted = set(BASE)
    for family in ("cpp", "cpp-libfuzzer"):
        for arch in ARCHES:
            path = root / "packages" / f"{family}.{arch}"
            names = []
            for line in path.read_text().splitlines():
                name, _ = PIN.fullmatch(line).groups()
                names.append((name, f"{name}:{arch}"))
                wanted.add(f"{name}:{arch}")
            if not names:
                raise ValueError("empty package list")
            pins[path] = names
    candidates = dict(line.split("=", 1) for line in query(image, sorted(wanted)).splitlines())
    if set(candidates) != wanted:
        raise ValueError("missing package candidates")
    for key, value in candidates.items():
        if not PIN.fullmatch(key.split(":")[0] + "=" + value):
            raise ValueError("invalid package candidate for " + key)
    for name in BASE:
        text, count = re.subn(rf"(?<= ){name}=[^ ]+", name + "=" + candidates[name], text)
        if count != 1:
            raise ValueError("expected one version pin for " + name)
    dockerfile.write_text(text)
    for path, names in pins.items():
        path.write_text("".join(f"{name}={candidates[key]}\n" for name, key in names))


def query_image(image, names):
    return subprocess.check_output(
        ["docker", "run", "--rm", "--platform=linux/amd64", image,
         "/bin/sh", "-c", QUERY, "query", *names], text=True, timeout=600,
    )


if __name__ == "__main__":
    update(Path(__file__).resolve().parent, query_image)

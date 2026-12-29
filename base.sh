#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/watchdog"
git -C "${1:-../watchdog}" archive 48fc4f82fd896412686ef2c9815f9384932add7c | tar -C "$tmp/watchdog" -xf -
cp Dockerfile .dockerignore "$tmp/"
docker build --target runtime -t yafuzzer-base:check "$tmp/"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint /bin/sh yafuzzer-base:check -ec '
  test -x /yafwd && test ! -e /control && test ! -d /src && test ! -e /usr/local/go
  test "$(id -u)" = 65534
  dpkg-query -W make ca-certificates
  /yafwd -h
'

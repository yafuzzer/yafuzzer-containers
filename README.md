# Yafuzzer containers

The fixed offline control image uses Debian 13 Slim on amd64 and arm64.
The Go toolchain is mounted only during compilation. Both stages share
the same Debian packages. The image contains yafwd 0.1.2 and a ten-second
inert binary emitting one synthetic observation. No uploaded code runs.

Run `bash check.sh /path/to/yafuzzer-watchdog` with Docker BuildKit and
Python 3. This exports the pinned commit, builds, runs without networking,
and checks the recorded outcome.

Use feature branches into develop and then main. Manually tag reviewed
main as control-vMAJOR.MINOR.PATCH. Never reuse tags. Both native jobs
test their images and emit SPDX inventories. Only a tag can publish to
ghcr.io/yafuzzer/control. Set package visibility to public in GHCR on
first publication and verify anonymous access before release. Verify
the signed provenance for the index with gh attestation verify against
yafuzzer/yafuzzer-containers. Pin the platform manifest in project locks.

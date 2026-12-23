# Yafuzzer containers

The fixed offline control image uses Debian 13 Slim on amd64 and arm64.
The Go toolchain is mounted only during compilation. Both stages share
the same Debian packages. The image contains yafwd 0.1.2 and a ten-second
inert binary emitting one synthetic observation. No uploaded code runs.

Run `bash check.sh /path/to/yafuzzer-watchdog` with Docker BuildKit and
Python 3. This exports the pinned commit, builds, runs without networking,
and checks the recorded outcome.

The control is an internal integration fixture. CI builds it directly from
this checkout on native amd64 and arm64 runners and keeps only SPDX reports.
The image stays on the test host as `yafuzzer-control:check`. It has no
release tags, registry package or independent version lifecycle. GHCR is
reserved for user-facing environments.

Daemon integration tests pin this repository by commit, run the same check
and use the freshly built image on the same runner. The build downloads
base layers and Debian packages as needed. The test process runs offline.
